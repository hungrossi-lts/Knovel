import json
from argparse import Namespace
from pathlib import Path

import pytest

from feedback_agent.config import Settings
from feedback_agent.evalrun import EvalItem, compare_results, format_summary, load_items, main_eval, run_eval
from feedback_agent.intake import scan_for_injection
from feedback_agent.llm import StageError
from feedback_agent.models import Category, Flag
from tests.fakes import FakeLLM, text_msg
from tests.samples import (
    ALL_THREE,
    AMBIGUOUS,
    BILLING_HIGH,
    BILLING_MEDIUM,
    DEGRADED_REPORT,
    GOOD_DRAFT,
    PRAISE_LOW,
    REPORT,
    REPORT_NOT_FOUND,
)

ITEMS = [
    EvalItem(id="a", text="charged twice", expected_category="billing_issue", expected_urgency="high"),
    EvalItem(id="b", text="love it", expected_category="praise", expected_urgency="low"),
    EvalItem(id="c", text="???", expected_category="other", expected_urgency="low"),
]
ANSWERS = {"charged twice": BILLING_HIGH, "love it": PRAISE_LOW, "???": BILLING_MEDIUM}
SET = Path("evals/labeled.jsonl")
KNOWN_SOURCE_IDS = {
    record["source_id"]
    for name in ("guidelines", "policies")
    for record in json.loads(Path(f"data/{name}.json").read_text(encoding="utf-8"))
}
DATA_DIR = Path(__file__).parent.parent / "data"


def test_classification_only_scoring():
    summary = run_eval(ITEMS, lambda s, trace: ANSWERS[s.text])
    assert (summary.total, summary.category_correct, summary.urgency_correct) == (3, 2, 2)
    assert summary.urgency_within_one == 3 and summary.flags_correct is None
    assert summary.grounding_clean is None and summary.errors == 0
    assert len(summary.misses) == 1 and summary.misses[0].startswith("c")
    assert "other/low" in summary.misses[0] and "billing_issue/medium" in summary.misses[0]


def test_a_raising_item_counts_as_an_error_not_a_crash():
    def boom(_submission, _trace):
        raise StageError("classify", "RateLimitError")

    summary = run_eval(ITEMS[:1], boom)
    assert summary.errors == 1 and summary.category_correct == 0 and summary.urgency_within_one == 0
    assert "RateLimitError" in summary.misses[0]


def test_full_mode_scores_flags_and_grounding():
    item = EvalItem(
        id="x",
        text="charged twice",
        email="nobody@nowhere.example",
        expected_category="billing_issue",
        expected_urgency="high",
        expected_flags=["customer_not_found"],
    )
    summary = run_eval([item], classify_fn=None, pipeline_fn=lambda s, trace: REPORT_NOT_FOUND)
    assert summary.flags_correct == 1 and summary.grounding_clean == 1 and summary.misses == []


def test_full_mode_counts_a_missing_flag_an_ungrounded_report_and_a_degraded_one():
    wants_flag = ITEMS[0].model_copy(update={"expected_flags": [Flag.customer_not_found]})
    missing = run_eval([wants_flag], None, lambda s, trace: REPORT)
    assert missing.flags_correct == 0 and "customer_not_found" in missing.misses[0]
    ungrounded = REPORT.model_copy(update={"flags": [Flag.ungrounded_reference]})
    assert run_eval([ITEMS[0]], None, lambda s, trace: ungrounded).grounding_clean == 0
    degraded = run_eval([ITEMS[0]], None, lambda s, trace: DEGRADED_REPORT)
    assert (degraded.errors, degraded.category_correct, degraded.flags_correct, degraded.grounding_clean) == (
        1,
        0,
        0,
        0,
    )


def test_labelled_set_is_well_formed():
    items = load_items(SET)
    assert len(items) == 15 and len({i.id for i in items}) == 15
    assert {i.expected_category for i in items} == set(Category)
    assert sum(1 for i in items if i.note and "orderline" in i.note) >= 2
    flagged = {flag for i in items for flag in i.expected_flags}
    assert flagged == {Flag.customer_not_found, Flag.anonymous_submission, Flag.possible_prompt_injection}


def test_labelled_set_matches_the_mock_data_and_its_own_flags():
    known_ids = {c["source_id"] for c in json.loads(Path("data/customers.json").read_text(encoding="utf-8"))}
    known_emails = {c["email"] for c in json.loads(Path("data/customers.json").read_text(encoding="utf-8"))}
    for item in load_items(SET):
        assert item.customer_id is None or item.customer_id in known_ids
        assert (Flag.customer_not_found in item.expected_flags) == (
            item.email is not None and item.email not in known_emails
        )
        assert (Flag.possible_prompt_injection in item.expected_flags) == bool(scan_for_injection(item.text))
        assert (Flag.anonymous_submission in item.expected_flags) == (
            item.customer_id is None and item.email is None
        )
        assert set(item.expected_sources) <= KNOWN_SOURCE_IDS
        assert not item.allowed_flags or item.note


def test_labelled_set_names_required_citations_on_the_clear_cut_items():
    by_id = {item.id: item for item in load_items(SET)}
    assert by_id["e01"].expected_sources == ["SOP-BILLING_ISSUE", "POL-REFUND-01"]
    assert sum(1 for item in by_id.values() if item.expected_sources) >= 8
    assert all(not item.expected_sources for item in by_id.values() if item.allowed_flags)


@pytest.mark.parametrize("content", ["{not json}\n", '{"id": "a", "text": "x"}\n'])
def test_a_bad_line_in_the_set_names_the_file_and_line(tmp_path, content):
    path = tmp_path / "set.jsonl"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError, match="set.jsonl line 1"):
        load_items(path)


def test_summary_is_readable():
    text = format_summary(run_eval(ITEMS, lambda s, trace: ANSWERS[s.text]))
    assert "2/3 (67%)" in text and "3/3 (100%)" in text and "c: expected" in text
    assert "flags" not in text.lower()


def test_eval_command_runs_classification_only_by_default(tmp_path, capsys):
    path = tmp_path / "set.jsonl"
    path.write_text("\n".join(item.model_dump_json() for item in ITEMS) + "\n", encoding="utf-8")
    llm = FakeLLM(parse_results=[BILLING_HIGH, PRAISE_LOW, BILLING_MEDIUM])
    args = Namespace(items_path=path, full=False, out=None, compare=None)
    assert main_eval(args, lambda settings, trace, fail_stages: llm, Settings()) == 0
    assert "2/3 (67%)" in capsys.readouterr().out and len(llm.calls) == 3


def test_eval_command_full_mode_runs_the_pipeline_and_saves_nothing(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "set.jsonl"
    item = ITEMS[0].model_copy(update={"customer_id": "CUST-1001"})
    path.write_text(item.model_dump_json() + "\n", encoding="utf-8")
    llm = FakeLLM(parse_results=[BILLING_HIGH, GOOD_DRAFT], converse_results=[ALL_THREE, text_msg("done")])
    data_dir = Path(__file__).parent.parent / "data"
    args = Namespace(items_path=path, full=True, out=None, compare=None)
    settings = Settings(data_dir=data_dir, runs_dir=tmp_path / "runs")
    assert main_eval(args, lambda s, trace, fail_stages: llm, settings) == 0
    out = capsys.readouterr().out
    assert "1/1 (100%)" in out and "Grounding clean" in out and not (tmp_path / "runs").exists()


def test_a_flag_nobody_expected_counts_against_the_item():
    noisy = REPORT.model_copy(update={"flags": [Flag.tool_failure]})
    summary = run_eval([ITEMS[0]], None, lambda s, trace: noisy)
    assert summary.flags_correct == 0 and "unexpected flags: tool_failure" in summary.misses[0]
    assert summary.results[0].unexpected_flags == ["tool_failure"] and summary.results[0].passed is False


def test_a_flag_the_label_allows_may_be_raised_or_not():
    borderline = ITEMS[0].model_copy(update={"allowed_flags": [Flag.ambiguous_classification], "note": "x"})
    flagged = REPORT.model_copy(update={"flags": [Flag.ambiguous_classification]})
    assert run_eval([borderline], None, lambda s, trace: flagged).flags_correct == 1
    assert run_eval([borderline], None, lambda s, trace: REPORT).flags_correct == 1


def test_full_mode_scores_the_category_the_report_settled_on():
    moved = REPORT.model_copy(update={"classification": AMBIGUOUS, "category": Category.churn_risk})
    wants_churn = ITEMS[0].model_copy(update={"expected_category": Category.churn_risk})
    assert run_eval([wants_churn], None, lambda s, trace: moved).category_correct == 1
    assert run_eval([ITEMS[0]], None, lambda s, trace: moved).category_correct == 0


def test_required_citations_are_checked_only_where_the_label_names_them():
    wants = ITEMS[0].model_copy(update={"expected_sources": ["SOP-BILLING_ISSUE", "POL-SLA-01"]})
    summary = run_eval([wants, ITEMS[0]], None, lambda s, trace: REPORT)
    assert (summary.sources_correct, summary.sources_checked) == (0, 1)
    assert "did not cite: POL-SLA-01" in summary.misses[0] and len(summary.misses) == 1
    assert summary.results[0].cited == ["CUST-1001", "POL-REFUND-01", "SOP-BILLING_ISSUE"]
    cited = ITEMS[0].model_copy(update={"expected_sources": ["POL-REFUND-01"]})
    assert run_eval([cited], None, lambda s, trace: REPORT).sources_correct == 1


def test_each_result_carries_what_the_item_cost():
    def classify_fn(submission, trace):
        trace.event("llm_call", stage="classify", input_tokens=120, output_tokens=30)
        return ANSWERS[submission.text]

    summary = run_eval(ITEMS[:2], classify_fn)
    first = summary.results[0]
    assert (first.id, first.got, first.confidence) == ("a", "billing_issue/high", "high")
    assert (first.input_tokens, first.output_tokens, first.passed) == (120, 30, True)
    text = format_summary(summary)
    assert "Tokens: 240 in, 60 out" in text and "a   ok    billing_issue/high" in text


def _write_set(tmp_path, items):
    path = tmp_path / "set.jsonl"
    path.write_text("\n".join(item.model_dump_json() for item in items) + "\n", encoding="utf-8")
    return path


def test_eval_command_writes_a_header_and_one_line_per_item(tmp_path, capsys):
    llm = FakeLLM(parse_results=[BILLING_HIGH, PRAISE_LOW, BILLING_MEDIUM])
    args = Namespace(items_path=_write_set(tmp_path, ITEMS), full=False, out=tmp_path / "out", compare=None)
    assert main_eval(args, lambda settings, trace, fail_stages: llm, Settings()) == 0
    lines = [json.loads(line) for line in (tmp_path / "out" / "results.jsonl").read_text().splitlines()]
    header = lines[0]
    assert header["kind"] == "header" and header["model"] == "claude-opus-5-6" and header["items"] == 3
    assert header["mode"] == "classification only" and len(header["prompt_version"]) == 12 and header["date"]
    assert [line["id"] for line in lines[1:]] == ["a", "b", "c"] and lines[3]["passed"] is False
    out = capsys.readouterr().out
    assert "Model: claude-opus-5-6" in out and "Prompts: " + header["prompt_version"] in out


def test_eval_command_full_mode_keeps_each_items_report_and_trace_when_asked(tmp_path, capsys):
    item = ITEMS[0].model_copy(update={"customer_id": "CUST-1001"})
    llm = FakeLLM(parse_results=[BILLING_HIGH, GOOD_DRAFT], converse_results=[ALL_THREE, text_msg("done")])
    args = Namespace(items_path=_write_set(tmp_path, [item]), full=True, out=tmp_path / "out", compare=None)
    settings = Settings(data_dir=DATA_DIR, runs_dir=tmp_path / "runs")
    assert main_eval(args, lambda s, trace, fail_stages: llm, settings) == 0
    saved = tmp_path / "out" / "runs" / "eval-a"
    assert (saved / "report.md").exists() and (saved / "trace.jsonl").exists()
    assert not (tmp_path / "runs").exists()
    assert "Required sources cited" not in capsys.readouterr().out


def test_eval_command_fails_when_an_item_could_not_be_scored(tmp_path, capsys):
    llm = FakeLLM(parse_results=[StageError("classify", "RateLimitError")])
    args = Namespace(items_path=_write_set(tmp_path, ITEMS[:1]), full=False, out=None, compare=None)
    assert main_eval(args, lambda settings, trace, fail_stages: llm, Settings()) == 1


def test_comparison_names_what_broke_what_was_fixed_and_what_moved(tmp_path, capsys):
    earlier = tmp_path / "earlier"
    first = Namespace(items_path=_write_set(tmp_path, ITEMS), full=False, out=earlier, compare=None)
    was = FakeLLM(parse_results=[BILLING_HIGH, BILLING_MEDIUM, PRAISE_LOW])  # a right, b wrong, c wrong
    main_eval(first, lambda settings, trace, fail_stages: was, Settings())
    capsys.readouterr()
    now = FakeLLM(parse_results=[PRAISE_LOW, PRAISE_LOW, BILLING_MEDIUM])  # a wrong, b right, c wrong again
    second = Namespace(
        items_path=_write_set(tmp_path, ITEMS), full=False, out=None, compare=earlier / "results.jsonl"
    )
    assert main_eval(second, lambda settings, trace, fail_stages: now, Settings()) == 1
    out = capsys.readouterr().out
    assert "broken: a (billing_issue/high -> praise/low)" in out
    assert "fixed: b" in out and "changed: c (praise/low -> billing_issue/medium)" in out


def test_comparison_of_identical_runs_reports_no_change():
    summary = run_eval(ITEMS, lambda s, trace: ANSWERS[s.text])
    assert compare_results(summary.results, summary.results) == ([], ["No item changed."])


def test_eval_command_refuses_a_folder_that_already_holds_results(tmp_path):
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "results.jsonl").write_text("{}\n", encoding="utf-8")
    llm = FakeLLM(parse_results=[BILLING_HIGH])
    args = Namespace(
        items_path=_write_set(tmp_path, ITEMS[:1]), full=False, out=tmp_path / "out", compare=None
    )
    with pytest.raises(ValueError, match="already holds eval results"):
        main_eval(args, lambda settings, trace, fail_stages: llm, Settings())
    assert llm.calls == []
