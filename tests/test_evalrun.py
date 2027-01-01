import json
from argparse import Namespace
from pathlib import Path

import pytest

from feedback_agent.config import Settings
from feedback_agent.evalrun import EvalItem, format_summary, load_items, main_eval, run_eval
from feedback_agent.intake import scan_for_injection
from feedback_agent.llm import StageError
from feedback_agent.models import Category, Flag
from tests.fakes import FakeLLM, text_msg
from tests.samples import (
    ALL_THREE,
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


def test_classification_only_scoring():
    summary = run_eval(ITEMS, lambda s: ANSWERS[s.text])
    assert (summary.total, summary.category_correct, summary.urgency_correct) == (3, 2, 2)
    assert summary.urgency_within_one == 3 and summary.flags_correct is None
    assert summary.grounding_clean is None and summary.errors == 0
    assert len(summary.misses) == 1 and summary.misses[0].startswith("c")
    assert "other/low" in summary.misses[0] and "billing_issue/medium" in summary.misses[0]


def test_a_raising_item_counts_as_an_error_not_a_crash():
    def boom(_):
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
    summary = run_eval([item], classify_fn=None, pipeline_fn=lambda s: REPORT_NOT_FOUND)
    assert summary.flags_correct == 1 and summary.grounding_clean == 1 and summary.misses == []


def test_full_mode_counts_a_missing_flag_an_ungrounded_report_and_a_degraded_one():
    wants_flag = ITEMS[0].model_copy(update={"expected_flags": [Flag.customer_not_found]})
    missing = run_eval([wants_flag], None, lambda s: REPORT)
    assert missing.flags_correct == 0 and "customer_not_found" in missing.misses[0]
    ungrounded = REPORT.model_copy(update={"flags": [Flag.ungrounded_reference]})
    assert run_eval([ITEMS[0]], None, lambda s: ungrounded).grounding_clean == 0
    degraded = run_eval([ITEMS[0]], None, lambda s: DEGRADED_REPORT)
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
        if Flag.anonymous_submission in item.expected_flags:
            assert item.customer_id is None and item.email is None


@pytest.mark.parametrize("content", ["{not json}\n", '{"id": "a", "text": "x"}\n'])
def test_a_bad_line_in_the_set_names_the_file_and_line(tmp_path, content):
    path = tmp_path / "set.jsonl"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError, match="set.jsonl line 1"):
        load_items(path)


def test_summary_is_readable():
    text = format_summary(run_eval(ITEMS, lambda s: ANSWERS[s.text]))
    assert "2/3 (67%)" in text and "3/3 (100%)" in text and "c: expected" in text
    assert "flags" not in text.lower()


def test_eval_command_runs_classification_only_by_default(tmp_path, capsys):
    path = tmp_path / "set.jsonl"
    path.write_text("\n".join(item.model_dump_json() for item in ITEMS) + "\n", encoding="utf-8")
    llm = FakeLLM(parse_results=[BILLING_HIGH, PRAISE_LOW, BILLING_MEDIUM])
    args = Namespace(items_path=path, full=False)
    assert main_eval(args, lambda settings, trace, fail_stages: llm, Settings()) == 0
    assert "2/3 (67%)" in capsys.readouterr().out and len(llm.calls) == 3


def test_eval_command_full_mode_runs_the_pipeline_and_saves_nothing(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "set.jsonl"
    item = ITEMS[0].model_copy(update={"customer_id": "CUST-1001"})
    path.write_text(item.model_dump_json() + "\n", encoding="utf-8")
    llm = FakeLLM(parse_results=[BILLING_HIGH, GOOD_DRAFT], converse_results=[ALL_THREE, text_msg("done")])
    data_dir = Path(__file__).parent.parent / "data"
    args = Namespace(items_path=path, full=True)
    settings = Settings(data_dir=data_dir, runs_dir=tmp_path / "runs")
    assert main_eval(args, lambda s, trace, fail_stages: llm, settings) == 0
    out = capsys.readouterr().out
    assert "1/1 (100%)" in out and "Grounding clean" in out and not (tmp_path / "runs").exists()
