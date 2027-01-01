"""A small labelled set and a scorer. It measures the agent; it is not used to tune it."""

import json
import sys
from argparse import Namespace
from collections.abc import Callable
from dataclasses import dataclass, field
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
    FeedbackReport,
    FeedbackSubmission,
    Flag,
    ReportStatus,
    Urgency,
)
from feedback_agent.pipeline import run_pipeline
from feedback_agent.tools import DataStore
from feedback_agent.trace import Trace

ClassifyFn = Callable[[FeedbackSubmission], Classification]
PipelineFn = Callable[[FeedbackSubmission], FeedbackReport]


class EvalItem(BaseModel):
    id: str
    text: str
    customer_id: str | None = None
    email: str | None = None
    expected_category: Category
    expected_urgency: Urgency
    expected_flags: list[Flag] = Field(default_factory=list)
    note: str | None = None


@dataclass
class EvalSummary:
    total: int = 0
    category_correct: int = 0
    urgency_correct: int = 0
    urgency_within_one: int = 0
    errors: int = 0
    flags_correct: int | None = None
    grounding_clean: int | None = None
    misses: list[str] = field(default_factory=list)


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


def _score(summary: EvalSummary, item: EvalItem, got: Classification, flags: list[Flag] | None) -> None:
    category_ok = got.category is item.expected_category
    urgency_ok = got.urgency is item.expected_urgency
    summary.category_correct += category_ok
    summary.urgency_correct += urgency_ok
    summary.urgency_within_one += abs(got.urgency.rank - item.expected_urgency.rank) <= 1
    missing: list[Flag] = []
    if flags is not None:
        missing = [flag for flag in item.expected_flags if flag not in flags]
        summary.flags_correct += not missing
        summary.grounding_clean += Flag.ungrounded_reference not in flags
    if category_ok and urgency_ok and not missing:
        return
    expected = f"{item.expected_category}/{item.expected_urgency}"
    line = f"{item.id}: expected {expected}, got {got.category}/{got.urgency}"
    if missing:
        line += f"; missing flags: {', '.join(missing)}"
    summary.misses.append(line)


def run_eval(
    items: list[EvalItem], classify_fn: ClassifyFn | None, pipeline_fn: PipelineFn | None = None
) -> EvalSummary:
    """Score classification only, or the whole pipeline when pipeline_fn is given."""
    full = pipeline_fn is not None
    summary = EvalSummary(
        total=len(items), flags_correct=0 if full else None, grounding_clean=0 if full else None
    )
    for item in items:
        submission = _submission(item)
        try:
            if pipeline_fn is not None:
                report = pipeline_fn(submission)
                if report.status is ReportStatus.needs_manual_triage or report.classification is None:
                    raise StageError("pipeline", report.error or "no classification")
                _score(summary, item, report.classification, report.flags)
            elif classify_fn is not None:
                _score(summary, item, classify_fn(submission), None)
            else:
                raise ValueError("run_eval needs classify_fn or pipeline_fn")
        except StageError as err:
            summary.errors += 1
            summary.misses.append(f"{item.id}: failed ({err})")
    return summary


def _ratio(count: int, total: int) -> str:
    percent = round(100 * count / total) if total else 0
    return f"{count}/{total} ({percent}%)"


def format_summary(summary: EvalSummary) -> str:
    rows = [
        ("Category correct", summary.category_correct),
        ("Urgency exact", summary.urgency_correct),
        ("Urgency within one level", summary.urgency_within_one),
        ("Failed items", summary.errors),
    ]
    if summary.flags_correct is not None and summary.grounding_clean is not None:
        rows.append(("Expected flags raised", summary.flags_correct))
        rows.append(("Grounding clean", summary.grounding_clean))
    lines = [f"Items: {summary.total}"]
    lines += [f"{label + ':':<26}{_ratio(count, summary.total)}" for label, count in rows]
    if summary.misses:
        lines += ["", "Misses:", *(f"  {miss}" for miss in summary.misses)]
    return "\n".join(lines)


def main_eval(args: Namespace, llm_factory: Callable[..., Any], settings: Settings) -> int:
    items = load_items(args.items_path)
    trace = Trace("eval", echo=False)
    llm = llm_factory(settings, trace, frozenset())
    mode = "full pipeline" if args.full else "classification only"
    print(f"Scoring {len(items)} items ({mode}). This calls the model.", file=sys.stderr)
    if args.full:
        store = DataStore(settings.data_dir)

        def pipeline_fn(submission: FeedbackSubmission) -> FeedbackReport:
            return run_pipeline(submission, llm, store, Trace(submission.id, echo=False), settings)

        summary = run_eval(items, None, pipeline_fn)
    else:
        summary = run_eval(items, lambda submission: classify(llm, submission))
    print(format_summary(summary))
    return 0
