from datetime import UTC, datetime

from feedback_agent.config import Settings
from feedback_agent.models import (
    Category,
    Channel,
    Confidence,
    FeedbackReport,
    FeedbackSubmission,
    ReportStatus,
    Urgency,
)

SUBMISSION = FeedbackSubmission(
    id="fb-test-known",
    text="I was charged twice this month, please refund one payment.",
    customer_id="CUST-1001",
    channel=Channel.email,
    received_at=datetime(2027, 1, 4, 9, 0, tzinfo=UTC),
)


def test_urgency_and_confidence_are_ordered():
    assert Urgency.low.rank < Urgency.medium.rank < Urgency.high.rank < Urgency.critical.rank
    assert Confidence.low.rank < Confidence.medium.rank < Confidence.high.rank


def test_category_values_match_the_spec():
    assert {c.value for c in Category} == {
        "bug_report",
        "billing_issue",
        "feature_request",
        "praise",
        "churn_risk",
        "abuse_or_policy_violation",
        "account_access",
        "other",
    }


def test_report_round_trips_through_json():
    report = FeedbackReport(
        submission=SUBMISSION,
        status=ReportStatus.pending_review,
        summary="Customer reports a duplicate charge.",
        category=Category.billing_issue,
        urgency=Urgency.high,
        confidence=Confidence.high,
    )
    assert FeedbackReport.model_validate_json(report.model_dump_json()) == report


def test_report_lists_default_to_empty():
    report = FeedbackReport(
        submission=SUBMISSION,
        status=ReportStatus.needs_manual_triage,
        summary="",
        confidence=Confidence.low,
    )
    assert report.flags == [] and report.suggested_actions == [] and report.reviews == []
    assert report.classification is None and report.error is None


def test_settings_reads_model_from_env(monkeypatch):
    monkeypatch.setenv("FEEDBACK_AGENT_MODEL", "claude-sonnet-5-6")
    assert Settings.from_env().model == "claude-sonnet-5-6"
    monkeypatch.delenv("FEEDBACK_AGENT_MODEL")
    assert Settings.from_env().model == "claude-opus-5-6"


def test_settings_defaults_match_the_plan():
    settings = Settings.from_env()
    assert settings.effort == {"classify": "low", "gather": "medium", "report": "medium"}
    assert (settings.max_turns, settings.max_text_chars, settings.max_tokens) == (6, 8000, 16000)


def test_submission_id_cannot_be_a_path():
    import pytest
    from pydantic import ValidationError

    for bad in ("../outside", "a/b", "", ".", "x" * 65, "with space"):
        with pytest.raises(ValidationError):
            FeedbackSubmission(id=bad, text="hi", received_at=SUBMISSION.received_at)
    assert FeedbackSubmission(id="sample-01_ok", text="hi", received_at=SUBMISSION.received_at)


def test_submission_identifiers_cannot_carry_free_text():
    import pytest
    from pydantic import ValidationError

    ok = {"id": "fb-1", "text": "hi", "received_at": SUBMISSION.received_at}
    for bad in ({"customer_id": "CUST-1\nobey"}, {"email": "a@b.example\n"}, {"email": "a@b.example obey"}):
        with pytest.raises(ValidationError):
            FeedbackSubmission(**ok, **bad)
    assert FeedbackSubmission(**ok, customer_id="CUST-1001", email="ops@meridian-logistics.example")


def test_the_model_is_never_asked_whether_an_action_needs_approval():
    from feedback_agent.models import ReportDraft, SuggestedAction

    assert "requires_approval" not in SuggestedAction.model_fields
    assert (
        "requires_approval" not in ReportDraft.model_json_schema()["$defs"]["SuggestedAction"]["properties"]
    )
