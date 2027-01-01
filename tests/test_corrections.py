from feedback_agent.corrections import cases_from_reviews, write_cases
from feedback_agent.evalrun import load_items, run_eval
from feedback_agent.models import Category, Flag, Urgency
from feedback_agent.review import decide
from feedback_agent.runs import save_run
from feedback_agent.trace import Trace
from tests.samples import DEGRADED_REPORT, FOLLOW_UP, REPORT, REPORT_NOT_FOUND


def saved(tmp_path, report=REPORT):
    save_run(report, Trace(report.submission.id, echo=False), tmp_path)
    return report.submission.id


def test_a_corrected_report_becomes_a_labelled_case(tmp_path):
    rid = saved(tmp_path, REPORT_NOT_FOUND)
    decide(tmp_path, rid, "rejected", reviewer="dana", note="They are leaving", correct_category="churn_risk")
    cases, skipped = cases_from_reviews(tmp_path)
    (case,) = cases
    assert skipped == 0 and case.id == rid and case.text == REPORT_NOT_FOUND.submission.text
    assert case.email == REPORT_NOT_FOUND.submission.email and case.customer_id is None
    assert case.expected_category is Category.churn_risk
    assert case.expected_urgency is REPORT_NOT_FOUND.urgency  # the officer left the urgency as it was
    assert case.allowed_flags == list(Flag) and case.expected_flags == []
    assert "dana" in case.note and "They are leaving" in case.note


def test_a_corrected_urgency_replaces_the_reports_own(tmp_path):
    rid = saved(tmp_path)
    decide(
        tmp_path, rid, "overridden", reviewer="dana", replacement_action="Call", correct_urgency="critical"
    )
    (case,) = cases_from_reviews(tmp_path)[0]
    assert case.expected_urgency is Urgency.critical and case.expected_category is REPORT.category


def test_reports_nobody_corrected_are_not_cases(tmp_path):
    saved(tmp_path)
    decide(tmp_path, saved(tmp_path, REPORT_NOT_FOUND), "approved", reviewer="dana")
    assert cases_from_reviews(tmp_path) == ([], 0)
    assert cases_from_reviews(tmp_path / "missing") == ([], 0)


def test_corrections_that_cannot_be_replayed_are_counted_not_exported(tmp_path):
    follow_up = REPORT.model_copy(update={"submission": FOLLOW_UP})
    decide(
        tmp_path,
        saved(tmp_path, follow_up),
        "rejected",
        reviewer="dana",
        note="No",
        correct_category="praise",
    )
    degraded = DEGRADED_REPORT.model_copy(
        update={"submission": DEGRADED_REPORT.submission.model_copy(update={"id": "fb-test-degraded"})}
    )
    decide(tmp_path, saved(tmp_path, degraded), "rejected", reviewer="dana", note="No", correct_urgency="low")
    assert cases_from_reviews(tmp_path) == ([], 2)


def test_written_cases_load_as_an_eval_set(tmp_path):
    decide(tmp_path, saved(tmp_path), "rejected", reviewer="dana", note="No", correct_category="praise")
    cases, _ = cases_from_reviews(tmp_path)
    path = tmp_path / "out" / "cases.jsonl"
    write_cases(path, cases)
    assert load_items(path) == cases


def test_writing_no_cases_leaves_an_empty_file_rather_than_a_stale_one(tmp_path):
    path = tmp_path / "cases.jsonl"
    path.write_text("stale\n", encoding="utf-8")
    write_cases(path, [])
    assert path.read_text(encoding="utf-8") == ""


def test_a_corrected_case_passes_when_the_replay_gets_it_right_whatever_flags_it_raises(tmp_path):
    decide(tmp_path, saved(tmp_path), "rejected", reviewer="dana", note="No", correct_category="churn_risk")
    (case,) = cases_from_reviews(tmp_path)[0]
    replay = REPORT.model_copy(
        update={"category": Category.churn_risk, "flags": [Flag.ambiguous_classification]}
    )
    summary = run_eval([case], None, lambda submission, trace: replay)
    assert summary.results[0].passed, summary.misses
