from pathlib import Path

import pytest

from feedback_agent.evidence import EvidenceLog
from feedback_agent.gather import SOURCE_TOOLS, gather_context, required_sources
from feedback_agent.llm import StageError
from feedback_agent.prompts import GATHER_SYSTEM
from feedback_agent.tools import DataStore, ToolBox
from feedback_agent.trace import Trace
from tests.fakes import FakeLLM, api_response, text_msg, tool_use_msg
from tests.samples import ALL_THREE, ANONYMOUS, BILLING_HIGH, KNOWN_CUSTOMER, UNKNOWN_EMAIL, UNKNOWN_LOOKUP

ONLY_CUSTOMER = tool_use_msg(("lookup_customer", {"customer_id": "CUST-1001", "email": None}))
GUIDELINE_AND_POLICY = tool_use_msg(
    ("get_workflow_guideline", {"category": "billing_issue"}),
    ("search_policies", {"query": "refund", "category": None}),
)


def run(converse_results, submission=KNOWN_CUSTOMER, fail_tools=frozenset(), max_turns=6):
    llm = FakeLLM(converse_results=converse_results)
    box = ToolBox(
        DataStore(Path("data")),
        EvidenceLog(),
        Trace("t", echo=False),
        fail_tools,
        customer_id=submission.customer_id,
        email=submission.email,
    )
    return gather_context(llm, box, submission, BILLING_HIGH, max_turns), llm, box


def test_required_sources_depend_on_whether_the_submission_names_a_customer():
    assert required_sources(KNOWN_CUSTOMER) == {"customer", "guideline", "policy"}
    assert required_sources(UNKNOWN_EMAIL) == {"customer", "guideline", "policy"}
    assert required_sources(ANONYMOUS) == {"guideline", "policy"}
    assert set(SOURCE_TOOLS) == {"customer", "guideline", "policy"}


def test_happy_path_collects_all_sources_in_two_turns():
    result, llm, box = run([ALL_THREE, text_msg("Found the customer, SOP and refund policy.")])
    assert result.missing_sources == [] and result.turns == 2 and result.customer_found is True
    assert result.notes == "Found the customer, SOP and refund policy."
    assert {"CUST-1001", "SOP-BILLING_ISSUE", "POL-REFUND-01"} <= box.evidence.ids()
    assert llm.calls[0][1] == "gather" and llm.calls[0][2] == GATHER_SYSTEM


def test_parallel_tool_results_go_back_in_one_user_message():
    _, llm, _ = run([ALL_THREE, text_msg("done")])
    second_call_messages = llm.calls[1][3]
    results = second_call_messages[-1]["content"]
    assert second_call_messages[-1]["role"] == "user" and len(results) == 3
    assert [r["tool_use_id"] for r in results] == ["toolu_1", "toolu_2", "toolu_3"]
    assert all(r["type"] == "tool_result" and r["is_error"] is False for r in results)
    assert second_call_messages[-2] == {"role": "assistant", "content": ALL_THREE.content}


def test_missing_source_gets_exactly_one_nudge():
    result, llm, _ = run([ONLY_CUSTOMER, text_msg("done"), text_msg("still done")])
    assert result.missing_sources == ["guideline", "policy"] and result.turns == 3
    assert "guideline" in llm.calls[2][3][-1]["content"]
    assert result.notes == "still done"


def test_nudge_can_be_satisfied():
    result, _, _ = run([ONLY_CUSTOMER, text_msg("done"), GUIDELINE_AND_POLICY, text_msg("now done")])
    assert result.missing_sources == [] and result.notes == "now done"


def test_anonymous_submission_does_not_require_a_customer():
    two = tool_use_msg(
        ("get_workflow_guideline", {"category": "praise"}),
        ("search_policies", {"query": "feedback", "category": None}),
    )
    result, _, _ = run([two, text_msg("done")], submission=ANONYMOUS)
    assert result.missing_sources == [] and result.customer_found is None


def test_unknown_customer_is_attempted_and_reported():
    result, _, _ = run([UNKNOWN_LOOKUP, text_msg("No such customer.")], submission=UNKNOWN_EMAIL)
    assert result.customer_found is False and result.missing_sources == []


def test_tool_failure_is_returned_to_the_model_and_recorded():
    result, llm, _ = run(
        [ALL_THREE, text_msg("Policy search failed.")], fail_tools=frozenset({"search_policies"})
    )
    assert result.tool_failures == ["search_policies"] and result.missing_sources == []
    assert llm.calls[1][3][-1]["content"][2]["is_error"] is True


def test_lookup_of_someone_else_is_refused_and_recorded():
    snooping = tool_use_msg(
        ("get_customer_history", {"customer_id": "CUST-1003"}),
        ("lookup_customer", {"customer_id": "CUST-1001", "email": None}),
    )
    result, llm, box = run([snooping, GUIDELINE_AND_POLICY, text_msg("done")])
    assert result.denied_tools == ["get_customer_history"] and result.tool_failures == []
    assert llm.calls[1][3][-1]["content"][0]["is_error"] is True
    assert not box.evidence.has("TKT-2003")


def test_turn_cap_stops_a_model_that_keeps_calling_tools():
    again = tool_use_msg(("search_policies", {"query": "refund", "category": None}))
    result, llm, _ = run([again] * 10, max_turns=3)
    assert result.turns == 3 and len(llm.calls) == 3 and result.notes == ""
    assert result.missing_sources == ["customer", "guideline"]


def test_a_response_that_failed_schema_enforcement_is_discarded_and_none_of_its_tools_run():
    broken = api_response("schema_enforcement_failed", content=ONLY_CUSTOMER.content)
    result, llm, box = run([broken, ALL_THREE, text_msg("done")])
    assert result.turns == 3 and result.missing_sources == []
    assert len(llm.calls[1][3]) == 1  # the discarded response was not added to the conversation
    assert [e["tool"] for e in box.trace.events if e["kind"] == "tool_call"].count("lookup_customer") == 1


def test_model_failure_propagates():
    with pytest.raises(StageError):
        run([StageError("gather", "RateLimitError")])


def test_the_result_says_whether_the_nudge_fired_and_whether_the_cap_was_hit():
    clean, _, _ = run([ALL_THREE, text_msg("done")])
    assert (clean.nudged, clean.capped) == (False, False)
    nudged, _, _ = run([ONLY_CUSTOMER, text_msg("done"), GUIDELINE_AND_POLICY, text_msg("now done")])
    assert (nudged.nudged, nudged.capped) == (True, False)
    capped, _, _ = run([ONLY_CUSTOMER] * 3, max_turns=3)
    assert capped.capped is True and capped.notes == ""
