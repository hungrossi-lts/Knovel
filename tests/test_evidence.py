import json

from feedback_agent.evidence import EvidenceLog


def test_evidence_tracks_ids_and_attempts():
    log = EvidenceLog()
    log.record_attempt("lookup_customer")
    log.add("lookup_customer", [{"source_id": "CUST-1001", "name": "Meridian"}])
    assert log.has("CUST-1001") and not log.has("CUST-9999")
    assert log.ids() == {"CUST-1001"}
    assert log.attempted() == {"lookup_customer"}
    assert "CUST-1001" in log.as_prompt_block()


def test_prompt_block_is_json_in_insertion_order_without_duplicates():
    log = EvidenceLog()
    log.add("search_policies", [{"source_id": "POL-REFUND-01", "title": "Refund policy"}])
    log.add("lookup_customer", [{"source_id": "CUST-1001", "name": "Meridian"}])
    log.add("search_policies", [{"source_id": "POL-REFUND-01", "title": "Refund policy"}])
    block = json.loads(log.as_prompt_block())
    assert [entry["source_id"] for entry in block] == ["POL-REFUND-01", "CUST-1001"]
    assert block[0]["retrieved_by"] == "search_policies"


def test_empty_log_renders_an_empty_list():
    assert json.loads(EvidenceLog().as_prompt_block()) == []
