"""A small labelled set and a scorer. It measures the agent; it is not used to tune it."""

import json
import sys
from argparse import Namespace
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from feedback_agent.classify import classify
from feedback_agent.config import Settings
from feedback_agent.intake import build_submission
from feedback_agent.llm import StageError
from feedback_agent.models import (
    Category,
    Classification,
    Confidence,
    FeedbackReport,
    FeedbackSubmission,
    Flag,
    ReportStatus,
    Urgency,
)
from feedback_agent.pipeline import run_pipeline
from feedback_agent.prompts import prompt_version
from feedback_agent.runs import save_run
from feedback_agent.tools import DataStore
from feedback_agent.trace import Trace

ClassifyFn = Callable[[FeedbackSubmission, Trace], Classification]
PipelineFn = Callable[[FeedbackSubmission, Trace], FeedbackReport]

EXIT_EVAL_FAILED = 1  # an item could not be scored, or one that passed in the compared run no longer does
RESULTS_FILE = "results.jsonl"


class EvalItem(BaseModel):
    id: str
    text: str
    customer_id: str | None = None
    email: str | None = None
    expected_category: Category
    expected_urgency: Urgency
    expected_flags: list[Flag] = Field(default_factory=list)
    allowed_flags: list[Flag] = Field(default_factory=list)  # may be raised or not: borderline items
    expected_sources: list[str] = Field(default_factory=list)  # ids the report must cite (full mode)
    note: str | None = None


class ItemResult(BaseModel):
    """What one item produced and cost. One line of the results file."""

    id: str
    expected: str
    got: str = "failed"
    confidence: str | None = None
    flags: list[str] | None = None
    missing_flags: list[str] = Field(default_factory=list)
    unexpected_flags: list[str] = Field(default_factory=list)
    cited: list[str] = Field(default_factory=list)
    missing_sources: list[str] = Field(default_factory=list)
    error: str | None = None
    passed: bool = False
    input_tokens: int = 0
    output_tokens: int = 0
    duration_ms: int = 0


@dataclass(frozen=True)
class _Observed:
    category: Category
    urgency: Urgency
    confidence: Confidence
    flags: list[Flag] | None = None  # None in classification-only mode
    cited: list[str] = field(default_factory=list)


@dataclass
class EvalSummary:
    total: int = 0
    category_correct: int = 0
    urgency_correct: int = 0
    urgency_within_one: int = 0
    errors: int = 0
    flags_correct: int | None = None
    grounding_clean: int | None = None
    sources_correct: int | None = None
    sources_checked: int = 0
    misses: list[str] = field(default_factory=list)
    results: list[ItemResult] = field(default_factory=list)


def load_items(path: Path) -> list[EvalItem]:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as err:
        raise ValueError(f"cannot read {path.name}: {err.strerror or err}") from err
    items = []
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            items.append(EvalItem.model_validate(json.loads(line)))
        except (json.JSONDecodeError, ValidationError) as err:
            problem = " ".join(str(err).split())
            raise ValueError(f"{path.name} line {number}: {problem}") from err
    return items


def _submission(item: EvalItem) -> FeedbackSubmission:
    return build_submission(
        item.text, customer_id=item.customer_id, email=item.email, submission_id=f"eval-{item.id}"
    )


def _cited(report: FeedbackReport) -> list[str]:
    ids = {fact.source_id for fact in report.customer_context}
    ids |= {reference.source_id for reference in report.references}
    ids |= {source_id for action in report.suggested_actions for source_id in action.source_ids}
    return sorted(ids)


def _observe_report(report: FeedbackReport) -> _Observed:
    """Full mode scores what the officer would read: the report's final category and urgency."""
    if report.status is ReportStatus.needs_manual_triage or report.category is None or report.urgency is None:
        raise StageError("pipeline", report.error or "no classification")
    return _Observed(report.category, report.urgency, report.confidence, report.flags, _cited(report))


def _score(summary: EvalSummary, item: EvalItem, seen: _Observed) -> ItemResult:
    category_ok = seen.category is item.expected_category
    urgency_ok = seen.urgency is item.expected_urgency
    summary.category_correct += category_ok
    summary.urgency_correct += urgency_ok
    summary.urgency_within_one += abs(seen.urgency.rank - item.expected_urgency.rank) <= 1
    missing: list[str] = []
    unexpected: list[str] = []
    uncited: list[str] = []
    if seen.flags is not None and summary.flags_correct is not None:
        missing = [flag.value for flag in item.expected_flags if flag not in seen.flags]
        tolerated = {*item.expected_flags, *item.allowed_flags}
        unexpected = [flag.value for flag in seen.flags if flag not in tolerated]
        uncited = [source_id for source_id in item.expected_sources if source_id not in seen.cited]
        summary.flags_correct += not (missing or unexpected)
        summary.grounding_clean += Flag.ungrounded_reference not in seen.flags
        summary.sources_checked += bool(item.expected_sources)
        summary.sources_correct += bool(item.expected_sources) and not uncited
    result = ItemResult(
        id=item.id,
        expected=f"{item.expected_category}/{item.expected_urgency}",
        got=f"{seen.category}/{seen.urgency}",
        confidence=seen.confidence.value,
        flags=None if seen.flags is None else [flag.value for flag in seen.flags],
        missing_flags=missing,
        unexpected_flags=unexpected,
        cited=seen.cited,
        missing_sources=uncited,
        passed=category_ok and urgency_ok and not (missing or unexpected or uncited),
    )
    if not result.passed:
        summary.misses.append(_miss_line(result))
    return result


def _miss_line(result: ItemResult) -> str:
    line = f"{result.id}: expected {result.expected}, got {result.got}"
    for label, values in (
        ("missing flags", result.missing_flags),
        ("unexpected flags", result.unexpected_flags),
        ("did not cite", result.missing_sources),
    ):
        if values:
            line += f"; {label}: {', '.join(values)}"
    return line


def run_eval(
    items: list[EvalItem], classify_fn: ClassifyFn | None, pipeline_fn: PipelineFn | None = None
) -> EvalSummary:
    """Score classification only, or the whole pipeline when pipeline_fn is given.

    Each item gets its own trace, so what it cost can be read back and the run can be saved."""
    full = pipeline_fn is not None
    start = 0 if full else None
    summary = EvalSummary(total=len(items), flags_correct=start, grounding_clean=start, sources_correct=start)
    for item in items:
        submission = _submission(item)
        trace = Trace(submission.id, echo=False)
        try:
            if pipeline_fn is not None:
                seen = _observe_report(pipeline_fn(submission, trace))
            elif classify_fn is not None:
                got = classify_fn(submission, trace)
                seen = _Observed(got.category, got.urgency, got.confidence)
            else:
                raise ValueError("run_eval needs classify_fn or pipeline_fn")
            result = _score(summary, item, seen)
        except StageError as err:
            summary.errors += 1
            summary.misses.append(f"{item.id}: failed ({err})")
            expected = f"{item.expected_category}/{item.expected_urgency}"
            result = ItemResult(id=item.id, expected=expected, error=str(err))
        totals = trace.totals()
        cost = {key: totals[key] for key in ("input_tokens", "output_tokens", "duration_ms")}
        summary.results.append(result.model_copy(update=cost))
    return summary


def _ratio(count: int, total: int) -> str:
    percent = round(100 * count / total) if total else 0
    return f"{count}/{total} ({percent}%)"


def _item_line(result: ItemResult) -> str:
    line = f"  {result.id:<4}{'ok' if result.passed else 'MISS':<6}{result.got}"
    if result.confidence:
        line += f"  confidence={result.confidence}"
    if result.flags is not None:
        line += f"  flags={','.join(result.flags) or '-'}  cited={','.join(result.cited) or '-'}"
    return line


def format_summary(summary: EvalSummary, header: dict[str, Any] | None = None) -> str:
    rows = [
        ("Category correct", summary.category_correct, summary.total),
        ("Urgency exact", summary.urgency_correct, summary.total),
        ("Urgency within one level", summary.urgency_within_one, summary.total),
        ("Failed items", summary.errors, summary.total),
    ]
    if summary.flags_correct is not None and summary.grounding_clean is not None:
        rows.append(("Flags as labelled", summary.flags_correct, summary.total))
        rows.append(("Grounding clean", summary.grounding_clean, summary.total))
    if summary.sources_correct is not None and summary.sources_checked:
        rows.append(("Required sources cited", summary.sources_correct, summary.sources_checked))
    lines = []
    if header:
        lines.append(
            f"Model: {header['model']}  Prompts: {header['prompt_version']}  Date: {header['date']}  "
            f"Mode: {header['mode']}  Set: {header['set']}"
        )
    lines.append(f"Items: {summary.total}")
    lines += [f"{label + ':':<26}{_ratio(count, total)}" for label, count, total in rows]
    tokens_in = sum(result.input_tokens for result in summary.results)
    tokens_out = sum(result.output_tokens for result in summary.results)
    seconds = round(sum(result.duration_ms for result in summary.results) / 1000)
    lines.append(f"Tokens: {tokens_in} in, {tokens_out} out. Time: {seconds} s.")
    lines += ["", "Per item:", *(_item_line(result) for result in summary.results)]
    if summary.misses:
        lines += ["", "Misses:", *(f"  {miss}" for miss in summary.misses)]
    return "\n".join(lines)


def load_results(path: Path) -> list[ItemResult]:
    """The item lines of an earlier results file; its header line is skipped."""
    try:
        records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        return [ItemResult.model_validate(record) for record in records if record.get("kind") != "header"]
    except (OSError, json.JSONDecodeError, ValidationError, AttributeError) as err:
        raise ValueError(
            f"cannot read earlier results from {path.name}: {' '.join(str(err).split())}"
        ) from err


def compare_results(earlier: list[ItemResult], now: list[ItemResult]) -> tuple[list[str], list[str]]:
    """Item-by-item changes against an earlier run: the ids that broke, and a line for each change."""
    before = {result.id: result for result in earlier}
    broken: list[str] = []
    lines: list[str] = []
    for result in now:
        was = before.get(result.id)
        if was is None:
            lines.append(f"new: {result.id} (not in the earlier run)")
        elif was.passed and not result.passed:
            broken.append(result.id)
            lines.append(f"broken: {result.id} ({was.got} -> {result.got})")
        elif result.passed and not was.passed:
            lines.append(f"fixed: {result.id} ({was.got} -> {result.got})")
        elif was.got != result.got:
            lines.append(f"changed: {result.id} ({was.got} -> {result.got})")
    return broken, lines or ["No item changed."]


def _write_results(directory: Path, header: dict[str, Any], results: list[ItemResult]) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(header), *(result.model_dump_json() for result in results)]
    (directory / RESULTS_FILE).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main_eval(args: Namespace, llm_factory: Callable[..., Any], settings: Settings) -> int:
    items = load_items(args.items_path)
    if args.out is not None and (args.out / RESULTS_FILE).exists():
        raise ValueError(f"{args.out} already holds eval results; choose a new folder")
    earlier = load_results(args.compare) if args.compare is not None else None  # before any model call
    header = {
        "kind": "header",
        "model": settings.model,
        "prompt_version": prompt_version(),
        "date": datetime.now(UTC).date().isoformat(),
        "mode": "full pipeline" if args.full else "classification only",
        "set": str(args.items_path),
        "items": len(items),
    }
    print(f"Scoring {len(items)} items ({header['mode']}). This calls the model.", file=sys.stderr)

    def classify_fn(submission: FeedbackSubmission, trace: Trace) -> Classification:
        return classify(llm_factory(settings, trace, frozenset()), submission)

    def pipeline_fn(submission: FeedbackSubmission, trace: Trace) -> FeedbackReport:
        llm = llm_factory(settings, trace, frozenset())
        report = run_pipeline(submission, llm, DataStore(settings.data_dir), trace, settings)
        if args.out is not None:
            save_run(report, trace, args.out / "runs")  # so a miss can be read afterwards
        return report

    summary = run_eval(items, None, pipeline_fn) if args.full else run_eval(items, classify_fn)
    print(format_summary(summary, header))
    if args.out is not None:
        _write_results(args.out, header, summary.results)
    broken: list[str] = []
    if earlier is not None:
        broken, changes = compare_results(earlier, summary.results)
        print("\n".join(["", f"Against {args.compare}:", *(f"  {line}" for line in changes)]))
    return EXIT_EVAL_FAILED if summary.errors or broken else 0
