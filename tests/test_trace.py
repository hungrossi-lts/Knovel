import io
import json

import pytest

from feedback_agent.trace import Trace


def test_events_are_numbered_and_echoed():
    out = io.StringIO()
    trace = Trace("run-1", stream=out)
    trace.event("tool_call", tool="lookup_customer", ok=True)
    trace.event("flag", flag="customer_not_found")
    assert trace.events[0]["seq"] == 1 and trace.events[0]["kind"] == "tool_call"
    assert trace.events[1]["seq"] == 2 and "at" in trace.events[1]
    assert "lookup_customer" in out.getvalue()


def test_echo_can_be_turned_off():
    out = io.StringIO()
    Trace("run-1", echo=False, stream=out).event("flag", flag="tool_failure")
    assert out.getvalue() == ""


def test_stage_records_success_with_duration():
    trace = Trace("run-1", echo=False)
    with trace.stage("classify"):
        pass
    assert [e["kind"] for e in trace.events] == ["stage_start", "stage_end"]
    assert trace.events[1]["ok"] is True and trace.events[1]["duration_ms"] >= 0
    assert trace.events[0]["stage"] == "classify"


def test_stage_records_failure_and_reraises():
    trace = Trace("run-1", echo=False)
    with pytest.raises(RuntimeError):
        with trace.stage("classify"):
            raise RuntimeError("boom")
    assert [e["kind"] for e in trace.events] == ["stage_start", "stage_end"]
    assert trace.events[1]["ok"] is False


def test_save_writes_jsonl_and_text(tmp_path):
    trace = Trace("run-1", echo=False)
    trace.event("flag", flag="customer_not_found")
    trace.save(tmp_path)
    lines = (tmp_path / "trace.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1 and json.loads(lines[0])["flag"] == "customer_not_found"
    assert "customer_not_found" in (tmp_path / "trace.txt").read_text(encoding="utf-8")


def test_non_serialisable_values_do_not_break_saving(tmp_path):
    trace = Trace("run-1", echo=False)
    trace.event("tool_call", tool="x", output={"when": object()})
    trace.save(tmp_path)
    assert (tmp_path / "trace.jsonl").exists()


def test_control_characters_are_made_visible_not_emitted(tmp_path):
    out = io.StringIO()
    trace = Trace("run-1", stream=out)
    trace.event("tool_call", tool="x", output="ok\x1b[2J\x1b]0;owned\x07 done\u202e")
    trace.save(tmp_path)
    for text in (out.getvalue(), (tmp_path / "trace.txt").read_text(encoding="utf-8")):
        assert "\x1b" not in text and "\x07" not in text and "\u202e" not in text
        assert "\\x1b" in text
    assert "ok" in out.getvalue() and "done" in out.getvalue()


def test_every_record_carries_the_run_id_but_the_text_line_does_not_repeat_it(tmp_path):
    trace = Trace("run-1", echo=False)
    trace.event("flag", flag="tool_failure")
    trace.save(tmp_path)
    assert json.loads((tmp_path / "trace.jsonl").read_text(encoding="utf-8"))["run_id"] == "run-1"
    assert "run_id" not in (tmp_path / "trace.txt").read_text(encoding="utf-8")


def test_totals_count_model_calls_tokens_tool_calls_and_tool_errors():
    trace = Trace("run-1", echo=False)
    trace.event("llm_call", stage="classify", input_tokens=100, output_tokens=20)
    trace.event("llm_call", stage="gather", error="boom")
    trace.event("tool_call", tool="lookup_customer", ok=True)
    trace.event("tool_call", tool="search_policies", ok=False, error="down")
    totals = trace.totals()
    assert totals["llm_calls"] == 2 and totals["input_tokens"] == 100 and totals["output_tokens"] == 20
    assert totals["tool_calls"] == 2 and totals["tool_errors"] == 1 and totals["duration_ms"] >= 0
