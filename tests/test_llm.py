import anthropic
import httpx2
import pytest

from feedback_agent.config import Settings
from feedback_agent.llm import LLM, StageError
from feedback_agent.models import Classification, ReportDraft
from feedback_agent.trace import Trace
from tests.fakes import FakeAnthropic, api_response
from tests.samples import SOME_CLASSIFICATION, TEXT_BLOCK

_REQUEST = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
AN_API_CONNECTION_ERROR = anthropic.APIConnectionError(request=_REQUEST)
AN_AUTHENTICATION_ERROR = anthropic.AuthenticationError(
    "invalid x-api-key", response=httpx2.Response(401, request=_REQUEST), body=None
)
A_PERMISSION_ERROR = anthropic.PermissionDeniedError(
    "this key cannot use the requested model", response=httpx2.Response(403, request=_REQUEST), body=None
)
NO_CREDENTIALS_ERROR = TypeError(
    "Could not resolve authentication method. Expected one of api_key, auth_token, or credentials to be set."
)


def make(client, **kwargs):
    return LLM(client, Settings(), Trace("t", echo=False), **kwargs)


def test_parse_returns_the_validated_object_and_sends_required_params():
    client = FakeAnthropic(parse_results=[api_response("end_turn", parsed_output=SOME_CLASSIFICATION)])
    assert make(client).parse("classify", "sys", "user", Classification) == SOME_CLASSIFICATION
    sent = client.requests[0]
    assert sent["model"] == "claude-opus-5-6" and sent["fallbacks"] == "default"
    assert sent["betas"] == ["server-side-fallback-2026-07-01"]
    assert sent["thinking"] == {"type": "adaptive", "display": "summarized"}
    assert sent["output_config"] == {"effort": "low"} and sent["output_format"] is Classification
    assert sent["max_tokens"] == 16000 and sent["system"] == "sys"
    assert sent["messages"] == [{"role": "user", "content": "user"}]
    assert "tool_choice" not in sent and "temperature" not in sent


def test_converse_sends_tools_and_the_stage_effort():
    client = FakeAnthropic(create_results=[api_response("tool_use")])
    tools = [{"name": "lookup_customer"}]
    response = make(client).converse("gather", "sys", [{"role": "user", "content": "hi"}], tools)
    assert response.stop_reason == "tool_use"
    assert client.requests[0]["tools"] == tools
    assert client.requests[0]["output_config"] == {"effort": "medium"}
    assert "tool_choice" not in client.requests[0]


def test_schema_failure_is_resent_once_then_fails():
    ok = api_response("end_turn", parsed_output=SOME_CLASSIFICATION)
    bad = api_response("schema_enforcement_failed")
    recovered = FakeAnthropic(parse_results=[bad, ok])
    assert make(recovered).parse("classify", "s", "u", Classification) == SOME_CLASSIFICATION
    assert len(recovered.requests) == 2
    with pytest.raises(StageError, match="no valid structured output"):
        make(FakeAnthropic(parse_results=[bad, bad])).parse("classify", "s", "u", Classification)


def test_unparseable_or_empty_output_is_resent_once_then_fails():
    ok = api_response("end_turn", parsed_output=SOME_CLASSIFICATION)
    empty = api_response("end_turn", parsed_output=None)
    try:
        Classification.model_validate({})
    except Exception as err:  # a real pydantic.ValidationError, as parse() raises on cut-short JSON
        cut_short = err
    assert make(FakeAnthropic(parse_results=[cut_short, ok])).parse("classify", "s", "u", Classification)
    with pytest.raises(StageError, match="no valid structured output"):
        make(FakeAnthropic(parse_results=[empty, empty])).parse("classify", "s", "u", Classification)


@pytest.mark.parametrize("stop", ["refusal", "max_tokens", "pause_turn"])
def test_abnormal_stop_fails_the_stage(stop):
    with pytest.raises(StageError, match=f"stopped: {stop}"):
        make(FakeAnthropic(create_results=[api_response(stop)])).converse("gather", "s", [], [])
    with pytest.raises(StageError, match=f"stopped: {stop}"):
        make(FakeAnthropic(parse_results=[api_response(stop)])).parse("report", "s", "u", ReportDraft)


def test_api_errors_become_stage_errors():
    client = FakeAnthropic(create_results=[AN_API_CONNECTION_ERROR])
    with pytest.raises(StageError) as err:
        make(client).converse("gather", "s", [], [])
    assert err.value.stage == "gather" and "APIConnectionError" in err.value.reason


def test_auth_failure_is_named():
    client = FakeAnthropic(parse_results=[AN_AUTHENTICATION_ERROR])
    with pytest.raises(StageError, match="^classify: authentication"):
        make(client).parse("classify", "s", "u", Classification)


def test_a_permission_error_is_not_reported_as_missing_credentials():
    client = FakeAnthropic(parse_results=[A_PERMISSION_ERROR])
    with pytest.raises(StageError) as err:
        make(client).parse("classify", "s", "u", Classification)
    assert "authentication" not in err.value.reason
    assert (
        "PermissionDeniedError" in err.value.reason and "cannot use the requested model" in err.value.reason
    )


def test_missing_credentials_are_named_as_authentication():
    client = FakeAnthropic(create_results=[NO_CREDENTIALS_ERROR])
    with pytest.raises(StageError, match="^gather: authentication"):
        make(client).converse("gather", "s", [], [])


def test_other_type_errors_are_not_swallowed():
    client = FakeAnthropic(create_results=[TypeError("unexpected keyword argument 'bogus'")])
    with pytest.raises(TypeError, match="bogus"):
        make(client).converse("gather", "s", [], [])


def test_injected_fault_never_reaches_the_client():
    client = FakeAnthropic()
    with pytest.raises(StageError, match="report: injected fault"):
        make(client, fail_stages=frozenset({"report"})).parse("report", "s", "u", ReportDraft)
    assert client.requests == []


def test_each_call_is_traced():
    from types import SimpleNamespace

    thinking = SimpleNamespace(type="thinking", thinking="The customer needs a lookup first.")
    llm = make(FakeAnthropic(create_results=[api_response("end_turn", content=[thinking, TEXT_BLOCK])]))
    llm.converse("gather", "s", [{"role": "user", "content": "hi"}], [])
    event = llm.trace.events[-1]
    assert event["kind"] == "llm_call" and event["stage"] == "gather"
    assert event["stop_reason"] == "end_turn" and event["model"] == "claude-opus-5-6"
    assert (event["input_tokens"], event["output_tokens"]) == (120, 40)
    assert event["reasoning"] == "The customer needs a lookup first." and event["duration_ms"] >= 0


def test_failed_calls_are_traced_too():
    llm = make(FakeAnthropic(create_results=[AN_API_CONNECTION_ERROR]))
    with pytest.raises(StageError):
        llm.converse("gather", "s", [], [])
    assert (
        llm.trace.events[-1]["kind"] == "llm_call" and "APIConnectionError" in llm.trace.events[-1]["error"]
    )
