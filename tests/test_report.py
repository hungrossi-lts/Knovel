from feedback_agent.models import ReportDraft
from feedback_agent.prompts import REPORT_SYSTEM
from feedback_agent.report import write_report
from tests.fakes import FakeLLM
from tests.samples import BILLING_HIGH, GATHER_OK, GOOD_DRAFT, SUBMISSION, make_evidence


def test_report_call_sees_the_evidence_and_nothing_invented():
    llm = FakeLLM(parse_results=[GOOD_DRAFT])
    assert write_report(llm, SUBMISSION, BILLING_HIGH, make_evidence(), GATHER_OK) is GOOD_DRAFT
    payload = llm.calls[0][3]
    assert "POL-REFUND-01" in payload and "<customer_feedback>" in payload
    assert GATHER_OK.notes in payload
    assert llm.calls[0][1] == "report" and llm.calls[0][2] == REPORT_SYSTEM
    assert llm.schemas == [ReportDraft] and len(llm.calls) == 1
