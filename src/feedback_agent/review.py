"""Human review, as a file-backed stub: a queue to read and a decision to record.

Nothing the agent suggests is carried out by this system. An officer reads the report and
approves, overrides or rejects it; the decision is appended to the report's history. When the
report is unsure, the officer can instead put a question to the customer and record the reply,
which starts a follow-up run.
"""

import re
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path

from pydantic import ValidationError

from feedback_agent.intake import DEFAULT_MAX_CHARS
from feedback_agent.models import (
    Category,
    Clarification,
    FeedbackReport,
    FeedbackSubmission,
    ReportStatus,
    ReviewDecision,
    Urgency,
)
from feedback_agent.runs import ReportNotFound, list_reports, load_report, save_report

REVIEWABLE = {ReportStatus.pending_review, ReportStatus.needs_manual_triage}
DECISIONS = {
    "approved": ReportStatus.approved,
    "overridden": ReportStatus.overridden,
    "rejected": ReportStatus.rejected,
}
MAX_REVIEWER_CHARS = 80
MAX_QUESTION_CHARS = 500


class ReviewError(ValueError):
    """The decision cannot be recorded as given."""


def is_failed_attempt(report: FeedbackReport) -> bool:
    """A follow-up whose triage failed. The report it follows keeps its place in the queue, so this
    one records the attempt and is not a second case to decide."""
    return report.status is ReportStatus.needs_manual_triage and bool(report.submission.follow_up_of)


def list_pending(runs_dir: Path) -> list[FeedbackReport]:
    reports = list_reports(runs_dir)
    return [report for report in reports if report.status in REVIEWABLE and not is_failed_attempt(report)]


def _check(
    report: FeedbackReport,
    decision: str,
    reviewer: str,
    note: str | None,
    replacement_action: str | None,
    corrected: bool,
) -> None:
    if decision not in DECISIONS:
        raise ReviewError(f"unknown decision {decision!r}; expected one of: {', '.join(DECISIONS)}")
    _check_open(report, reviewer)
    if decision == "overridden" and not (replacement_action or "").strip():
        raise ReviewError("an override needs a replacement action")
    if decision == "rejected" and not (note or "").strip():
        raise ReviewError("a rejection needs a note saying why")
    if decision == "approved" and report.status is ReportStatus.needs_manual_triage:
        raise ReviewError("automatic triage failed for this report, so there is nothing to approve")
    if decision == "approved" and corrected:
        raise ReviewError("a correction goes with an override or a rejection, not an approval")


def _known(value: str | None, kind: type[StrEnum], what: str) -> StrEnum | None:
    if value is None:
        return None
    try:
        return kind(value)
    except ValueError:
        raise ReviewError(f"unknown {what} {value!r}; expected one of: {', '.join(kind)}") from None


def _check_open(report: FeedbackReport, reviewer: str) -> None:
    """Anything an officer does to a report needs their name and a report that is still waiting."""
    if not reviewer or len(reviewer) > MAX_REVIEWER_CHARS or len(reviewer.splitlines()) != 1:
        raise ReviewError(f"a reviewer name is required: one line, at most {MAX_REVIEWER_CHARS} characters")
    _check_waiting(report)


def _check_waiting(report: FeedbackReport) -> None:
    if is_failed_attempt(report):
        first = report.submission.follow_up_of
        raise ReviewError(
            f"report {report.submission.id} is a failed attempt at a follow-up of {first}; "
            f"decide {first}, or send the customer's reply to {first} again"
        )
    if report.superseded_by:
        raise ReviewError(
            f"report {report.submission.id} was already replaced by its follow-up {report.superseded_by}"
        )
    if report.status not in REVIEWABLE:
        raise ReviewError(f"report {report.submission.id} was already reviewed ({report.status})")


def decide(
    runs_dir: Path,
    report_id: str,
    decision: str,
    reviewer: str,
    note: str | None = None,
    replacement_action: str | None = None,
    correct_category: str | None = None,
    correct_urgency: str | None = None,
    now: datetime | None = None,
) -> FeedbackReport:
    """Record one decision on one report. On any error nothing is written."""
    report = load_report(runs_dir, report_id)
    reviewer = reviewer.strip()
    _check(report, decision, reviewer, note, replacement_action, bool(correct_category or correct_urgency))
    entry = ReviewDecision(
        decision=decision,
        reviewer=reviewer,
        note=note.strip() if note else None,
        replacement_action=replacement_action.strip() if replacement_action else None,
        correct_category=_known(correct_category, Category, "category"),
        correct_urgency=_known(correct_urgency, Urgency, "urgency"),
        decided_at=now or datetime.now(UTC),
    )
    updated = report.model_copy(update={"status": DECISIONS[decision], "reviews": [*report.reviews, entry]})
    save_report(updated, runs_dir)
    return updated


def _question_for(report: FeedbackReport, question: str | None) -> str:
    """The question that was asked: the officer's own, or the one the classifier suggested."""
    suggested = report.classification.clarifying_question if report.classification else None
    asked = " ".join((question or suggested or "").split())
    if not asked:
        raise ReviewError(
            "this report suggests no question for the customer; give the question that was asked"
        )
    if len(asked) > MAX_QUESTION_CHARS:
        raise ReviewError(f"the question must be at most {MAX_QUESTION_CHARS} characters")
    return asked


def start_follow_up(
    runs_dir: Path,
    report_id: str,
    answer: str,
    asked_by: str,
    question: str | None = None,
    now: datetime | None = None,
    max_chars: int = DEFAULT_MAX_CHARS,
) -> FeedbackSubmission:
    """The submission for a second triage: the original feedback plus the question asked and the
    customer's reply. Nothing is written; the caller runs it and then marks the first report."""
    report = load_report(runs_dir, report_id)
    asked_by, answer = asked_by.strip(), answer.strip()
    _check_open(report, asked_by)
    if not answer:
        raise ReviewError("the customer's reply is empty")
    if len(answer) > max_chars:
        raise ReviewError(f"the customer's reply is longer than {max_chars} characters")
    asked = Clarification(
        question=_question_for(report, question),
        answer=answer,
        asked_by=asked_by,
        answered_at=now or datetime.now(UTC),
    )
    first = report.submission
    conversation = [*first.clarifications, asked]
    root = re.sub(r"-r\d+$", "", first.id) if first.follow_up_of else first.id
    fields = first.model_dump() | {
        "id": f"{root}-r{len(conversation)}",
        "follow_up_of": first.id,
        "clarifications": conversation,
    }
    try:
        follow_up = FeedbackSubmission.model_validate(fields)
    except ValidationError:
        raise ReviewError(f"report id {first.id!r} is too long to number a follow-up") from None
    _check_id_is_free(runs_dir, follow_up.id, first.id)
    return follow_up


def _check_id_is_free(runs_dir: Path, follow_up_id: str, first_id: str) -> None:
    """A follow-up may replace an earlier attempt at the same follow-up, never another run."""
    try:
        existing = load_report(runs_dir, follow_up_id)
    except ReportNotFound:
        return
    if existing.submission.follow_up_of != first_id:
        raise ReviewError(
            f"a run named {follow_up_id} already exists and is not a follow-up of {first_id}; "
            "move it out of the runs folder first"
        )


def mark_superseded(runs_dir: Path, report_id: str, follow_up_id: str) -> FeedbackReport:
    """Take a report out of the queue once its follow-up exists, and point it at the follow-up."""
    report = load_report(runs_dir, report_id)
    _check_waiting(report)
    updated = report.model_copy(update={"status": ReportStatus.superseded, "superseded_by": follow_up_id})
    save_report(updated, runs_dir)
    return updated
