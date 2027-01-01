"""Turns officers' corrections into labelled test cases.

When an officer overrides or rejects a report and records what the category or urgency should have
been, that report becomes a case for the eval set. The agent is then measured against what people
said it got wrong. Nothing here changes a prompt: a person reads the eval result and decides.
"""

import json
from pathlib import Path

from feedback_agent.evalrun import EvalItem
from feedback_agent.models import FeedbackReport, Flag
from feedback_agent.runs import list_reports

_EVAL_PREFIX_CHARS = len("eval-")  # the eval runs a case under "eval-<id>", and ids stop at 64 characters
_MAX_ID_CHARS = 64 - _EVAL_PREFIX_CHARS


def _corrected(report: FeedbackReport) -> bool:
    last = report.reviews[-1] if report.reviews else None
    return bool(last and (last.correct_category or last.correct_urgency))


def _case(report: FeedbackReport) -> EvalItem | None:
    """The labelled case for one corrected report, or None when it cannot be replayed as a single
    message: a follow-up carries a conversation, and a failed run may have no category to fall back on."""
    submission, last = report.submission, report.reviews[-1]
    category = last.correct_category or report.category
    urgency = last.correct_urgency or report.urgency
    replayable = not submission.clarifications and len(submission.id) <= _MAX_ID_CHARS
    if not (replayable and category and urgency):
        return None
    why = f"Corrected by {last.reviewer} on {last.decided_at.date().isoformat()}"
    return EvalItem(
        id=submission.id,
        text=submission.text,
        customer_id=submission.customer_id,
        email=submission.email,
        expected_category=category,
        expected_urgency=urgency,
        allowed_flags=list(Flag),  # the officer judged the category and urgency, not the flags
        note=f"{why}: {last.note}" if last.note else why,
    )


def cases_from_reviews(runs_dir: Path) -> tuple[list[EvalItem], int]:
    """Every corrected report as a case, and how many corrected reports had to be left out."""
    found = [_case(report) for report in list_reports(runs_dir) if _corrected(report)]
    cases = [case for case in found if case is not None]
    return cases, len(found) - len(cases)


def write_cases(path: Path, cases: list[EvalItem]) -> None:
    """Write the cases as an eval set. The file is rebuilt from the runs each time, never appended to."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(case.model_dump(mode="json", exclude_defaults=True)) for case in cases]
    path.write_text("".join(f"{line}\n" for line in lines), encoding="utf-8")
