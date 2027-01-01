from pathlib import Path

import pytest

from feedback_agent.evidence import EvidenceLog
from feedback_agent.tools import (
    TOOL_DEFINITIONS,
    DataSourceError,
    DataStore,
    ToolBox,
    get_customer_history,
    get_workflow_guideline,
    lookup_customer,
    search_policies,
)
from feedback_agent.trace import Trace

store = DataStore(Path("data"))


def test_lookup_by_id_and_by_email():
    assert lookup_customer(store, "CUST-1001", None)["customer"]["tier"] == "enterprise"
    by_email = lookup_customer(store, None, "ops@meridian-logistics.example")
    assert by_email["customer"]["source_id"] == "CUST-1001"


def test_lookup_tolerates_case_and_whitespace():  # Review Focus 2
    assert lookup_customer(store, " cust-1001 ", None)["found"] is True
    assert lookup_customer(store, None, "  OPS@Meridian-Logistics.example ")["found"] is True


def test_unknown_customer_is_not_found_not_an_error():
    assert lookup_customer(store, None, "nobody@nowhere.example") == {"found": False}
    assert lookup_customer(store, None, None) == {"found": False}


def test_lookup_omits_history():
    customer = lookup_customer(store, "CUST-1001", None)["customer"]
    assert "tickets" not in customer and "invoices" not in customer


def test_history_returns_the_duplicate_invoices():
    ids = {i["source_id"] for i in get_customer_history(store, "CUST-1001")["invoices"]}
    assert {"INV-3001", "INV-3002"} <= ids
    assert get_customer_history(store, "CUST-9999") == {"found": False}


def test_guideline_per_category():
    guideline = get_workflow_guideline(store, "billing_issue")["guideline"]
    assert guideline["source_id"] == "SOP-BILLING_ISSUE"
    assert get_workflow_guideline(store, "not_a_category") == {"found": False}


def test_every_category_has_a_guideline():
    from feedback_agent.models import Category

    for category in Category:
        found = get_workflow_guideline(store, category.value)
        assert found["guideline"]["source_id"] == f"SOP-{category.value.upper()}"


def test_policy_search_ranks_refund_first_and_caps_at_three():
    results = search_policies(store, "refund for duplicate charge", "billing_issue")["results"]
    assert results[0]["source_id"] == "POL-REFUND-01" and len(results) <= 3
    assert set(results[0]) == {"source_id", "title", "text"}


def test_policy_search_with_no_match_is_empty():
    assert search_policies(store, "zzzz qqqq", None) == {"results": []}


def test_policy_search_category_alone_is_enough_to_match():
    ids = [r["source_id"] for r in search_policies(store, "zzzz", "feature_request")["results"]]
    assert ids == ["POL-FEATURE-01"]


def test_toolbox_records_evidence_and_trace():
    evidence, trace = EvidenceLog(), Trace("t", echo=False)
    box = ToolBox(store, evidence, trace, customer_id="CUST-1001")
    outcome = box.run("lookup_customer", {"customer_id": "CUST-1001", "email": None})
    assert not outcome.is_error and evidence.has("CUST-1001")
    assert box.customer_found is True and box.evidence is evidence
    assert trace.events[-1]["kind"] == "tool_call" and trace.events[-1]["ok"] is True
    assert trace.events[-1]["tool"] == "lookup_customer"


def test_toolbox_records_history_and_policy_ids():
    evidence = EvidenceLog()
    box = ToolBox(store, evidence, Trace("t", echo=False), customer_id="CUST-1001")
    box.run("get_customer_history", {"customer_id": "CUST-1001"})
    box.run("search_policies", {"query": "refund duplicate charge", "category": None})
    assert {"INV-3001", "INV-3002", "TKT-2001", "POL-REFUND-01"} <= evidence.ids()


def test_toolbox_not_found_is_a_normal_result():
    box = ToolBox(store, EvidenceLog(), Trace("t", echo=False), email="nobody@nowhere.example")
    outcome = box.run("lookup_customer", {"customer_id": None, "email": "nobody@nowhere.example"})
    assert not outcome.is_error and box.customer_found is False and box.failures == []


def test_toolbox_turns_bad_calls_into_error_results():  # Review Focus 1
    box = ToolBox(store, EvidenceLog(), Trace("t", echo=False))
    assert box.run("delete_customer", {}).is_error
    assert box.run("get_customer_history", {}).is_error
    assert box.run("search_policies", {"query": 5, "category": None}).is_error
    assert box.failures == ["delete_customer", "get_customer_history", "search_policies"]


def test_injected_fault_is_an_error_result_and_counts_as_attempted():
    evidence, trace = EvidenceLog(), Trace("t", echo=False)
    box = ToolBox(store, evidence, trace, fail_tools=frozenset({"search_policies"}))
    assert box.run("search_policies", {"query": "refund", "category": None}).is_error
    assert "search_policies" in evidence.attempted() and box.failures == ["search_policies"]
    assert trace.events[-1]["ok"] is False and "injected fault" in trace.events[-1]["error"]


def test_missing_data_file_names_the_file(tmp_path):
    with pytest.raises(DataSourceError, match="customers.json"):
        DataStore(tmp_path)


def test_corrupt_data_file_names_the_file(tmp_path):
    for name in ("customers.json", "guidelines.json"):
        (tmp_path / name).write_text("[]", encoding="utf-8")
    (tmp_path / "policies.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(DataSourceError, match="policies.json"):
        DataStore(tmp_path)


def test_tool_definitions_are_strict():
    assert {t["name"] for t in TOOL_DEFINITIONS} == {
        "lookup_customer",
        "get_customer_history",
        "get_workflow_guideline",
        "search_policies",
    }
    for tool in TOOL_DEFINITIONS:
        schema = tool["input_schema"]
        assert tool["strict"] is True and schema["additionalProperties"] is False
        assert set(schema["required"]) == set(schema["properties"])


def test_lookup_requires_both_identifiers_to_name_the_same_record():
    assert lookup_customer(store, "CUST-1001", "ops@meridian-logistics.example")["found"] is True
    mismatch = lookup_customer(store, "CUST-1001", "hello@foxglove-studio.example")
    assert mismatch["found"] is False and "do not match" in mismatch["reason"]
    assert lookup_customer(store, "CUST-1001", "nobody@nowhere.example")["found"] is False


def test_toolbox_only_looks_up_the_customer_who_submitted():
    evidence, trace = EvidenceLog(), Trace("t", echo=False)
    box = ToolBox(store, evidence, trace, customer_id="CUST-1005")
    outcome = box.run("lookup_customer", {"customer_id": "CUST-1001", "email": None})
    assert outcome.is_error and "submitted this feedback" in outcome.content
    assert not evidence.has("CUST-1001") and box.customer_found is None
    assert box.denials == ["lookup_customer"] and box.failures == []
    assert trace.events[-1]["ok"] is False and trace.events[-1]["denied"] is True


def test_toolbox_denies_history_for_another_customer():
    evidence = EvidenceLog()
    box = ToolBox(store, evidence, Trace("t", echo=False), customer_id="CUST-1005")
    assert box.run("get_customer_history", {"customer_id": "CUST-1001"}).is_error
    assert not evidence.has("INV-3001") and box.denials == ["get_customer_history"]
    assert not box.run("get_customer_history", {"customer_id": " cust-1005 "}).is_error


def test_history_is_limited_to_the_record_the_submission_resolves_to():
    box = ToolBox(store, EvidenceLog(), Trace("t", echo=False), email="ops@meridian-logistics.example")
    assert not box.run("get_customer_history", {"customer_id": "CUST-1001"}).is_error
    assert box.run("get_customer_history", {"customer_id": "CUST-1003"}).is_error


def mismatched_box():
    evidence = EvidenceLog()
    box = ToolBox(
        store,
        evidence,
        Trace("t", echo=False),
        customer_id="CUST-1001",
        email="hello@foxglove-studio.example",
    )
    return box, evidence


@pytest.mark.parametrize(
    "args",
    [
        {"customer_id": "CUST-1001", "email": None},
        {"customer_id": None, "email": "hello@foxglove-studio.example"},
        {"customer_id": None, "email": None},
    ],
)
def test_submission_with_disagreeing_identifiers_resolves_to_nobody(args):
    box, evidence = mismatched_box()
    outcome = box.run("lookup_customer", args)
    assert not outcome.is_error and "do not match" in outcome.content
    assert box.customer_found is False and evidence.ids() == set()


def test_submission_with_disagreeing_identifiers_gets_no_history():
    box, evidence = mismatched_box()
    own = box.run("get_customer_history", {"customer_id": "CUST-1001"})
    assert not own.is_error and '"found": false' in own.content and box.denials == []
    assert box.run("get_customer_history", {"customer_id": "CUST-1003"}).is_error
    assert evidence.ids() == set() and box.denials == ["get_customer_history"]


def test_lookup_uses_every_identifier_on_the_submission_whatever_the_model_omits():
    box = ToolBox(
        store,
        EvidenceLog(),
        Trace("t", echo=False),
        customer_id="CUST-1001",
        email="ops@meridian-logistics.example",
    )
    assert '"found": true' in box.run("lookup_customer", {"customer_id": None, "email": None}).content
    assert box.customer_found is True


def test_anonymous_submission_cannot_look_anyone_up():
    box = ToolBox(store, EvidenceLog(), Trace("t", echo=False))
    assert box.run("lookup_customer", {"customer_id": "CUST-1001", "email": None}).is_error
    assert box.run(
        "lookup_customer", {"customer_id": None, "email": "ops@meridian-logistics.example"}
    ).is_error
    empty = box.run("lookup_customer", {"customer_id": None, "email": None})
    assert not empty.is_error and box.customer_found is False


def test_history_for_the_submitters_own_unknown_id_is_not_found_not_a_refusal():  # review I1
    box = ToolBox(store, EvidenceLog(), Trace("t", echo=False), customer_id="CUST-9999")
    box.run("lookup_customer", {"customer_id": "CUST-9999", "email": None})
    outcome = box.run("get_customer_history", {"customer_id": " cust-9999 "})
    assert not outcome.is_error and '"found": false' in outcome.content
    assert box.denials == [] and box.customer_found is False


def test_the_submitter_may_be_named_by_either_identifier_of_the_resolved_record():  # review I1
    by_email = ToolBox(store, EvidenceLog(), Trace("t", echo=False), email="ops@meridian-logistics.example")
    both = {"customer_id": "CUST-1001", "email": "ops@meridian-logistics.example"}
    assert not by_email.run("lookup_customer", both).is_error and by_email.denials == []
    by_id = ToolBox(store, EvidenceLog(), Trace("t", echo=False), customer_id="CUST-1001")
    other_identifier = {"customer_id": None, "email": " OPS@Meridian-Logistics.example"}
    assert not by_id.run("lookup_customer", other_identifier).is_error and by_id.denials == []
    assert by_id.run("lookup_customer", {"customer_id": "CUST-1003", "email": None}).is_error
