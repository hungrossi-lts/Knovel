import pytest

from feedback_agent.classify import classify, is_ambiguous
from feedback_agent.llm import StageError
from feedback_agent.models import Category, Classification, Confidence
from feedback_agent.prompts import CLASSIFY_SYSTEM
from tests.fakes import FakeLLM
from tests.samples import BILLING_HIGH, SUBMISSION


def test_classify_makes_one_structured_call_with_wrapped_feedback():
    llm = FakeLLM(parse_results=[BILLING_HIGH])
    assert classify(llm, SUBMISSION) is BILLING_HIGH
    method, stage, system, payload = llm.calls[0]
    assert (method, stage) == ("parse", "classify") and system == CLASSIFY_SYSTEM
    assert "<customer_feedback>" in payload and SUBMISSION.text in payload
    assert len(llm.calls) == 1 and llm.schemas == [Classification]


def test_ambiguity_rule():
    assert not is_ambiguous(BILLING_HIGH)
    assert is_ambiguous(BILLING_HIGH.model_copy(update={"confidence": Confidence.low}))
    assert is_ambiguous(BILLING_HIGH.model_copy(update={"secondary_category": Category.churn_risk}))


def test_stage_error_propagates():
    with pytest.raises(StageError):
        classify(FakeLLM(parse_results=[StageError("classify", "stopped: refusal")]), SUBMISSION)
