import pytest

from feedback_agent.models import Category, ReportStatus, Urgency
from feedback_agent.review import (
    REVIEWABLE,
    ReviewError,
    decide,
    list_pending,
    mark_superseded,
    start_follow_up,
)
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


def test_second_review_is_refused_and_changes_nothing(tmp_path):
    rid = saved(tmp_path)
    decide(tmp_path, rid, "approved", reviewer="dana")
    before = (tmp_path / rid / "report.json").read_text()
    with pytest.raises(ReviewError, match="already reviewed"):
        decide(tmp_path, rid, "rejected", reviewer="sam", note="changed my mind")
    assert (tmp_path / rid / "report.json").read_text() == before


@pytest.mark.parametrize("report_id", ["nope", "../outside", ""])
def test_unknown_report_id(tmp_path, report_id):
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


ASKED = REPORT.model_copy(
    update={
        "classification": REPORT.classification.model_copy(update={"clarifying_question": "Which payment?"})
    }
)


def test_a_customer_reply_becomes_a_new_submission_linked_to_the_first(tmp_path):
    rid = saved(tmp_path, ASKED)
    follow_up = start_follow_up(tmp_path, rid, answer="  The second one.  ", asked_by="dana", now=FIXED_TIME)
    assert follow_up.id == f"{rid}-r1" and follow_up.follow_up_of == rid
    assert follow_up.text == ASKED.submission.text and follow_up.customer_id == ASKED.submission.customer_id
    assert follow_up.received_at == ASKED.submission.received_at
    (asked,) = follow_up.clarifications
    assert (asked.question, asked.answer, asked.asked_by) == ("Which payment?", "The second one.", "dana")
    assert asked.answered_at == FIXED_TIME
    assert load_report(tmp_path, rid) == ASKED  # starting a follow-up writes nothing


def test_the_officer_can_ask_a_question_of_their_own(tmp_path):
    follow_up = start_follow_up(
        tmp_path, saved(tmp_path), answer="Yes.", asked_by="dana", question="Refund it?"
    )
    assert follow_up.clarifications[0].question == "Refund it?"


def test_a_second_reply_keeps_the_first_and_numbers_on(tmp_path):
    first = start_follow_up(tmp_path, saved(tmp_path, ASKED), answer="The second one.", asked_by="dana")
    again = start_follow_up(
        tmp_path,
        saved(tmp_path, ASKED.model_copy(update={"submission": first})),
        answer="Card ending 4242.",
        asked_by="lee",
        question="Which card?",
    )
    assert again.id == f"{ASKED.submission.id}-r2" and again.follow_up_of == first.id
    assert [c.answer for c in again.clarifications] == ["The second one.", "Card ending 4242."]


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"answer": "   ", "asked_by": "dana", "question": "Q?"}, "reply is empty"),
        ({"answer": "x" * 8001, "asked_by": "dana", "question": "Q?"}, "longer than"),
        ({"answer": "Yes.", "asked_by": "dana"}, "question"),
        ({"answer": "Yes.", "asked_by": "dana", "question": "x" * 501}, "question"),
        ({"answer": "Yes.", "asked_by": "", "question": "Q?"}, "name"),
    ],
)
def test_a_reply_that_cannot_be_used_is_refused(tmp_path, kwargs, message):
    with pytest.raises(ReviewError, match=message):
        start_follow_up(tmp_path, saved(tmp_path), **kwargs)


def test_a_report_that_was_already_decided_cannot_be_reopened_by_a_reply(tmp_path):
    rid = saved(tmp_path, ASKED)
    decide(tmp_path, rid, "approved", reviewer="dana")
    with pytest.raises(ReviewError, match="already"):
        start_follow_up(tmp_path, rid, answer="Yes.", asked_by="dana")


def test_a_superseded_report_leaves_the_queue_and_points_at_its_follow_up(tmp_path):
    rid = saved(tmp_path, ASKED)
    report = mark_superseded(tmp_path, rid, f"{rid}-r1")
    assert report.status is ReportStatus.superseded and report.superseded_by == f"{rid}-r1"
    assert list_pending(tmp_path) == []
    assert f"Superseded by: `{rid}-r1`" in (tmp_path / rid / "report.md").read_text(encoding="utf-8")
    with pytest.raises(ReviewError, match=f"already replaced by its follow-up {rid}-r1"):
        decide(tmp_path, rid, "approved", reviewer="dana")


def test_an_override_can_record_the_right_category_and_urgency(tmp_path):
    rid = saved(tmp_path)
    report = decide(
        tmp_path,
        rid,
        "overridden",
        reviewer="dana",
        replacement_action="Call the customer",
        correct_category="churn_risk",
        correct_urgency="critical",
    )
    last = report.reviews[-1]
    assert last.correct_category is Category.churn_risk and last.correct_urgency is Urgency.critical
    text = (tmp_path / rid / "report.md").read_text(encoding="utf-8")
    assert "Correct category: `churn_risk`" in text and "Correct urgency: `critical`" in text


def test_a_rejection_can_record_the_right_category_alone(tmp_path):
    report = decide(
        tmp_path, saved(tmp_path), "rejected", reviewer="dana", note="Wrong", correct_category="praise"
    )
    assert (
        report.reviews[-1].correct_category is Category.praise and report.reviews[-1].correct_urgency is None
    )


def test_an_approval_cannot_carry_a_correction(tmp_path):
    rid = saved(tmp_path)
    with pytest.raises(ReviewError, match="correction"):
        decide(tmp_path, rid, "approved", reviewer="dana", correct_category="praise")
    assert load_report(tmp_path, rid).reviews == []


@pytest.mark.parametrize("wrong", [{"correct_category": "refunds"}, {"correct_urgency": "urgent"}])
def test_a_correction_must_use_a_known_category_and_urgency(tmp_path, wrong):
    rid = saved(tmp_path)
    with pytest.raises(ReviewError, match="expected one of"):
        decide(tmp_path, rid, "rejected", reviewer="dana", note="Wrong", **wrong)
    assert load_report(tmp_path, rid).reviews == []


def test_only_a_waiting_report_can_be_superseded(tmp_path):
    rid = saved(tmp_path)
    decide(tmp_path, rid, "approved", reviewer="dana")
    with pytest.raises(ReviewError, match="already"):
        mark_superseded(tmp_path, rid, f"{rid}-r1")
    assert load_report(tmp_path, rid).status is ReportStatus.approved


def test_an_id_too_long_to_number_is_refused(tmp_path):
    long_id = "a" * 62
    report = ASKED.model_copy(update={"submission": ASKED.submission.model_copy(update={"id": long_id})})
    with pytest.raises(ReviewError, match="too long"):
        start_follow_up(tmp_path, saved(tmp_path, report), answer="The second one", asked_by="dana")


def test_a_first_report_whose_id_ends_like_a_follow_up_keeps_its_whole_id(tmp_path):
    report = ASKED.model_copy(update={"submission": ASKED.submission.model_copy(update={"id": "ticket-r7"})})
    follow_up = start_follow_up(tmp_path, saved(tmp_path, report), answer="The second one", asked_by="dana")
    assert follow_up.id == "ticket-r7-r1" and follow_up.follow_up_of == "ticket-r7"
