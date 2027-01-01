"""Command line: triage one piece of feedback, work the review queue, run the eval set."""

import argparse
import dataclasses
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from feedback_agent.config import Settings
from feedback_agent.intake import build_submission, load_submission
from feedback_agent.llm import LLM, make_client
from feedback_agent.models import Category, Channel, FeedbackReport, FeedbackSubmission, ReportStatus, Urgency
from feedback_agent.pipeline import run_pipeline
from feedback_agent.review import decide, list_pending, mark_superseded, start_follow_up
from feedback_agent.runs import (
    ReportNotFound,
    RunExists,
    ensure_can_save,
    load_report,
    render_markdown,
    save_run,
)
from feedback_agent.tools import TOOL_DEFINITIONS, DataSourceError, DataStore
from feedback_agent.trace import Trace, visible

LLMFactory = Callable[[Settings, Trace, frozenset[str]], Any]

EXIT_OK = 0
EXIT_BAD_INPUT = 2
STAGES = ("classify", "gather", "report")
CREDENTIALS_HINT = "No working Claude credentials. Run: ant auth login   # or set ANTHROPIC_API_KEY"
CORRECTION_HELP = "What the report should have said. Kept as a labelled test case for the eval."
FAULT_HELP = "Exists to demonstrate failure handling: make {what} fail on purpose. Repeatable."


def default_llm_factory(settings: Settings, trace: Trace, fail_stages: frozenset[str]) -> LLM:
    return LLM(make_client(), settings, trace, fail_stages)


def _add_runs_dir(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--runs-dir", type=Path, default=None, help="Where runs are stored (default: runs).")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="feedback-agent",
        description="Triage customer feedback into a grounded report for a support officer to review.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    _add_run_command(commands)
    _add_review_command(commands)
    _add_eval_command(commands)
    return parser


def _add_run_command(commands: Any) -> None:
    run = commands.add_parser("run", help="Triage one piece of feedback.")
    source = run.add_mutually_exclusive_group(required=True)
    source.add_argument("--text", help="The feedback text.")
    source.add_argument("--file", type=Path, help="A JSON file holding the text and its metadata.")
    run.add_argument("--customer-id", help="Customer id supplied with the feedback (with --text).")
    run.add_argument("--email", help="Customer email supplied with the feedback (with --text).")
    run.add_argument("--channel", choices=[c.value for c in Channel], help="Where it arrived (with --text).")
    run.add_argument(
        "--fail-tool",
        action="append",
        default=[],
        choices=[tool["name"] for tool in TOOL_DEFINITIONS],
        help=FAULT_HELP.format(what="this tool"),
    )
    run.add_argument(
        "--fail-stage",
        action="append",
        default=[],
        choices=STAGES,
        help=FAULT_HELP.format(what="the model call of this stage"),
    )
    run.add_argument("--data-dir", type=Path, default=None, help="Mock data folder (default: data).")
    run.add_argument("--quiet", action="store_true", help="Do not print the trace while running.")
    _add_runs_dir(run)


def _add_review_command(commands: Any) -> None:
    review = commands.add_parser("review", help="Work the human review queue.")
    actions = review.add_subparsers(dest="action", required=True)
    _add_runs_dir(actions.add_parser("list", help="Reports waiting for a decision."))
    show = actions.add_parser("show", help="Print one report.")
    show.add_argument("report_id")
    _add_runs_dir(show)
    for name, text in (
        ("approve", "Accept the report as it stands."),
        ("override", "Replace the suggested action with your own."),
        ("reject", "Discard the report."),
    ):
        decision = actions.add_parser(name, help=text)
        decision.add_argument("report_id")
        decision.add_argument("--reviewer", required=True, help="Who is deciding.")
        decision.add_argument("--note", help="Why (required when rejecting).")
        if name == "override":
            decision.add_argument(
                "--action", required=True, dest="replacement_action", help="What should be done instead."
            )
        if name != "approve":
            decision.add_argument(
                "--category",
                choices=[c.value for c in Category],
                dest="correct_category",
                help=CORRECTION_HELP,
            )
            decision.add_argument(
                "--urgency", choices=[u.value for u in Urgency], dest="correct_urgency", help=CORRECTION_HELP
            )
        _add_runs_dir(decision)
    corrections = actions.add_parser(
        "corrections", help="Write every correction officers recorded as test cases for the eval."
    )
    corrections.add_argument("--out", type=Path, required=True, help="The eval set to write, for eval --set.")
    _add_runs_dir(corrections)
    reply = actions.add_parser(
        "reply", help="Record the customer's answer to a question and triage again (costs tokens)."
    )
    reply.add_argument("report_id")
    reply.add_argument("--answer", required=True, help="What the customer replied.")
    reply.add_argument("--question", help="What was asked (default: the question the report suggests).")
    reply.add_argument("--reviewer", required=True, help="Who put the question to the customer.")
    reply.add_argument("--data-dir", type=Path, default=None, help="Mock data folder (default: data).")
    reply.add_argument("--quiet", action="store_true", help="Do not print the trace while running.")
    _add_runs_dir(reply)


def _add_eval_command(commands: Any) -> None:
    evaluate = commands.add_parser("eval", help="Score the agent on the small labelled set (costs tokens).")
    evaluate.add_argument("--set", type=Path, default=Path("evals/labeled.jsonl"), dest="items_path")
    evaluate.add_argument(
        "--full", action="store_true", help="Run the whole pipeline, not only classification."
    )
    evaluate.add_argument("--data-dir", type=Path, default=None, help="Mock data folder (default: data).")
    evaluate.add_argument(
        "--out", type=Path, default=None, help="Folder for results.jsonl and, with --full, each item's run."
    )
    evaluate.add_argument(
        "--compare", type=Path, default=None, help="An earlier results.jsonl: print what changed against it."
    )


def _settings(args: argparse.Namespace) -> Settings:
    overrides = {
        key: value for key in ("runs_dir", "data_dir") if (value := getattr(args, key, None)) is not None
    }
    return dataclasses.replace(Settings.from_env(), **overrides)


def _run(args: argparse.Namespace, llm_factory: LLMFactory) -> int:
    settings = _settings(args)
    if args.file is not None:
        if args.customer_id or args.email or args.channel:
            raise ValueError(
                "--customer-id, --email and --channel apply only with --text; a --file carries its own"
            )
        submission = load_submission(args.file, settings.max_text_chars)
    else:
        submission = build_submission(
            args.text,
            customer_id=args.customer_id,
            email=args.email,
            channel=args.channel or Channel.web_form.value,
            max_chars=settings.max_text_chars,
        )
    report, directory = _triage_and_save(
        submission, settings, llm_factory, args.quiet, frozenset(args.fail_stage), frozenset(args.fail_tool)
    )
    _show(report, directory)
    return EXIT_OK


def _triage_and_save(
    submission: FeedbackSubmission,
    settings: Settings,
    llm_factory: LLMFactory,
    quiet: bool,
    fail_stages: frozenset[str] = frozenset(),
    fail_tools: frozenset[str] = frozenset(),
) -> tuple[FeedbackReport, Path]:
    ensure_can_save(settings.runs_dir, submission.id)  # before any model call is paid for
    store = DataStore(settings.data_dir)
    trace = Trace(submission.id, echo=not quiet)
    llm = llm_factory(settings, trace, fail_stages)
    report = run_pipeline(submission, llm, store, trace, settings, fail_tools)
    return report, save_run(report, trace, settings.runs_dir)


def _show(report: FeedbackReport, directory: Path) -> None:
    print(render_markdown(report))
    print(f"Saved to {directory}", file=sys.stderr)
    if report.error and "authentication" in report.error:
        print(CREDENTIALS_HINT, file=sys.stderr)


def _reply(args: argparse.Namespace, llm_factory: LLMFactory) -> int:
    """Triage again with the customer's answer, then retire the report the question came from."""
    settings = _settings(args)
    follow_up = start_follow_up(
        settings.runs_dir,
        args.report_id,
        answer=args.answer,
        asked_by=args.reviewer,
        question=args.question,
        max_chars=settings.max_text_chars,
    )
    report, directory = _triage_and_save(follow_up, settings, llm_factory, args.quiet)
    if report.status is ReportStatus.needs_manual_triage:
        # The first report is the better one to act on, so it keeps its place and the reply can be sent again.
        outcome = f"The second triage failed, so report {args.report_id} stays in the queue. Run this again."
    else:
        mark_superseded(settings.runs_dir, args.report_id, follow_up.id)
        outcome = f"Report {args.report_id} is now superseded by {follow_up.id}."
    _show(report, directory)
    print(outcome, file=sys.stderr)
    return EXIT_OK


def _queue_line(report: FeedbackReport) -> str:
    flags = ", ".join(report.flags) or "-"
    return (
        f"{report.submission.id}  {report.status}  category={report.category or '-'}  "
        f"urgency={report.urgency or '-'}  confidence={report.confidence}  flags={flags}"
    )


def _corrections(runs_dir: Path, out: Path) -> int:
    from feedback_agent.corrections import cases_from_reviews, write_cases  # pulls in the eval module

    cases, skipped = cases_from_reviews(runs_dir)
    write_cases(out, cases)
    print(f"Wrote {len(cases)} test case{'' if len(cases) == 1 else 's'} to {out}.")
    if skipped:
        print(f"Left out {skipped} corrected report(s) that cannot be replayed as a test case.")
    return EXIT_OK


def _review(args: argparse.Namespace, llm_factory: LLMFactory) -> int:
    if args.action == "reply":
        return _reply(args, llm_factory)
    runs_dir = _settings(args).runs_dir
    if args.action == "list":
        pending = list_pending(runs_dir)
        print("\n".join(_queue_line(report) for report in pending) or "No reports are waiting for review.")
        return EXIT_OK
    if args.action == "show":
        print(render_markdown(load_report(runs_dir, args.report_id)))
        return EXIT_OK
    if args.action == "corrections":
        return _corrections(runs_dir, args.out)
    decision = {"approve": "approved", "override": "overridden", "reject": "rejected"}[args.action]
    report = decide(
        runs_dir,
        args.report_id,
        decision,
        reviewer=args.reviewer,
        note=args.note,
        replacement_action=getattr(args, "replacement_action", None),
        correct_category=getattr(args, "correct_category", None),
        correct_urgency=getattr(args, "correct_urgency", None),
    )
    print(f"Report {report.submission.id} is now {report.status}.")
    return EXIT_OK


def main(argv: list[str] | None = None, llm_factory: LLMFactory | None = None) -> int:
    args = _build_parser().parse_args(argv)
    factory = llm_factory or default_llm_factory
    try:
        if args.command == "run":
            return _run(args, factory)
        if args.command == "review":
            return _review(args, factory)
        from feedback_agent.evalrun import main_eval  # imported here: only this command needs it

        return main_eval(args, factory, _settings(args))
    except (ValueError, ReportNotFound, RunExists, DataSourceError) as err:
        print(f"error: {visible(' '.join(str(err).split()))}", file=sys.stderr)
        return EXIT_BAD_INPUT
