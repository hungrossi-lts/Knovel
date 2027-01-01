import pytest

from feedback_agent.models import ReportStatus
from feedback_agent.review import REVIEWABLE, ReviewError, decide, list_pending
from feedback_agent.runs import ReportNotFound, load_report, save_run
from feedback_agent.trace import Trace
from tests.samples import DEGRADED_REPORT, FIXED_TIME, REPORT, REPORT_NOT_FOUND


def saved(tmp_path, report=REPORT):
    save_run(report, Trace(report.submission.id, echo=False), tmp_path)
    return report.submission.id


def test_approve_records_who_and_when(tmp_path):
    rid = saved(tmp_path)
    report = decide(tmp_path, rid, "approved", reviewer="dana", now=FIXED_TIME)
    assert report.status is ReportStatus.approved
    assert report.reviews[-1].reviewer == "dana" and report.reviews[-1].decided_at == FIXED_TIME
    assert load_report(tmp_path, rid).status is ReportStatus.approved
    assert "**approved** by dana" in (tmp_path / rid / "report.md").read_text(encoding="utf-8")


def test_a_decision_is_stamped_with_the_current_time_by_default(tmp_path):
    report = decide(tmp_path, saved(tmp_path), "approved", reviewer="dana")
    assert report.reviews[-1].decided_at.tzinfo is not None


def test_override_needs_a_replacement_action(tmp_path):
    rid = saved(tmp_path)
    with pytest.raises(ReviewError, match="replacement"):
        decide(tmp_path, rid, "overridden", reviewer="dana")
    report = decide(tmp_path, rid, "overridden", reviewer="dana", replacement_action="Escalate to finance")
    assert report.reviews[-1].replacement_action == "Escalate to finance"
    assert report.status is ReportStatus.overridden


def test_reject_needs_a_note(tmp_path):
    rid = saved(tmp_path)
    with pytest.raises(ReviewError, match="note"):
        decide(tmp_path, rid, "rejected", reviewer="dana")
    assert (
        decide(tmp_path, rid, "rejected", reviewer="dana", note="Wrong customer").status
        is ReportStatus.rejected
    )


@pytest.mark.parametrize("reviewer", ["", "   ", "dana\n## Review history", "x" * 81])
def test_a_reviewer_name_is_required_and_must_be_one_short_line(tmp_path, reviewer):
    rid = saved(tmp_path)
    with pytest.raises(ReviewError, match="reviewer"):
        decide(tmp_path, rid, "approved", reviewer=reviewer)
    assert load_report(tmp_path, rid).reviews == []


def test_an_unknown_decision_is_refused(tmp_path):
    with pytest.raises(ReviewError, match="decision"):
        decide(tmp_path, saved(tmp_path), "escalated", reviewer="dana")


def test_degraded_report_cannot_be_approved_but_can_be_overridden(tmp_path):
    rid = saved(tmp_path, DEGRADED_REPORT)
    with pytest.raises(ReviewError, match="nothing to approve"):
        decide(tmp_path, rid, "approved", reviewer="dana")
    overridden = decide(tmp_path, rid, "overridden", reviewer="dana", replacement_action="Handled by phone")
    assert overridden.status is ReportStatus.overridden


def test_second_review_is_refused_and_changes_nothing(tmp_path):  # Review Focus 5
    rid = saved(tmp_path)
    decide(tmp_path, rid, "approved", reviewer="dana")
    before = (tmp_path / rid / "report.json").read_text()
    with pytest.raises(ReviewError, match="already reviewed"):
        decide(tmp_path, rid, "rejected", reviewer="sam", note="changed my mind")
    assert (tmp_path / rid / "report.json").read_text() == before


@pytest.mark.parametrize("report_id", ["nope", "../outside", ""])
def test_unknown_report_id(tmp_path, report_id):  # Review Focus 5
    with pytest.raises(ReportNotFound):
        decide(tmp_path, report_id, "approved", reviewer="dana")


def test_list_pending_excludes_reviewed(tmp_path):
    rid = saved(tmp_path)
    assert [r.submission.id for r in list_pending(tmp_path)] == [rid]
    decide(tmp_path, rid, "approved", reviewer="dana")
    assert list_pending(tmp_path) == []


def test_list_pending_includes_reports_that_need_manual_triage(tmp_path):
    saved(tmp_path, DEGRADED_REPORT.model_copy(update={"submission": REPORT_NOT_FOUND.submission}))
    assert [r.status for r in list_pending(tmp_path)] == [ReportStatus.needs_manual_triage]
    assert REVIEWABLE == {ReportStatus.pending_review, ReportStatus.needs_manual_triage}
