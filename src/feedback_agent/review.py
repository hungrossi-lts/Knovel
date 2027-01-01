"""Human review, as a file-backed stub: a queue to read and a decision to record.

Nothing the agent suggests is carried out by this system. An officer reads the report and
approves, overrides or rejects it; the decision is appended to the report's history.
"""

from datetime import UTC, datetime
from pathlib import Path

from feedback_agent.models import FeedbackReport, ReportStatus, ReviewDecision
from feedback_agent.runs import list_reports, load_report, save_report

REVIEWABLE = {ReportStatus.pending_review, ReportStatus.needs_manual_triage}
DECISIONS = {
    "approved": ReportStatus.approved,
    "overridden": ReportStatus.overridden,
    "rejected": ReportStatus.rejected,
}
MAX_REVIEWER_CHARS = 80


class ReviewError(ValueError):
    """The decision cannot be recorded as given."""


def list_pending(runs_dir: Path) -> list[FeedbackReport]:
    return [report for report in list_reports(runs_dir) if report.status in REVIEWABLE]


def _check(
    report: FeedbackReport, decision: str, reviewer: str, note: str | None, replacement_action: str | None
) -> None:
    if decision not in DECISIONS:
        raise ReviewError(f"unknown decision {decision!r}; expected one of: {', '.join(DECISIONS)}")
    if not reviewer or len(reviewer) > MAX_REVIEWER_CHARS or len(reviewer.splitlines()) != 1:
        raise ReviewError(f"a reviewer name is required: one line, at most {MAX_REVIEWER_CHARS} characters")
    if report.status not in REVIEWABLE:
        raise ReviewError(f"report {report.submission.id} was already reviewed ({report.status})")
    if decision == "overridden" and not (replacement_action or "").strip():
        raise ReviewError("an override needs a replacement action")
    if decision == "rejected" and not (note or "").strip():
        raise ReviewError("a rejection needs a note saying why")
    if decision == "approved" and report.status is ReportStatus.needs_manual_triage:
        raise ReviewError("automatic triage failed for this report, so there is nothing to approve")


def decide(
    runs_dir: Path,
    report_id: str,
    decision: str,
    reviewer: str,
    note: str | None = None,
    replacement_action: str | None = None,
    now: datetime | None = None,
) -> FeedbackReport:
    """Record one decision on one report. On any error nothing is written."""
    report = load_report(runs_dir, report_id)
    reviewer = reviewer.strip()
    _check(report, decision, reviewer, note, replacement_action)
    entry = ReviewDecision(
        decision=decision,
        reviewer=reviewer,
        note=note.strip() if note else None,
        replacement_action=replacement_action.strip() if replacement_action else None,
        decided_at=now or datetime.now(UTC),
    )
    updated = report.model_copy(update={"status": DECISIONS[decision], "reviews": [*report.reviews, entry]})
    save_report(updated, runs_dir)
    return updated
