"""Scripted stand-ins for the model, so tests never touch the network."""

from types import SimpleNamespace
from typing import Any


def _next(queue: list[Any]) -> Any:
    if not queue:
        raise AssertionError("the fake was called more times than it was scripted for")
    item = queue.pop(0)
    if isinstance(item, BaseException):
        raise item
    return item


class FakeLLM:
    """Duck-types feedback_agent.llm.LLM. Each call returns or raises the next scripted entry."""

    def __init__(self, parse_results: Any = (), converse_results: Any = ()) -> None:
        self._parse = list(parse_results)
        self._converse = list(converse_results)
        self.calls: list[tuple[str, str, str, Any]] = []
        self.schemas: list[type] = []

    def parse(self, stage: str, system: str, user: str, schema: type) -> Any:
        self.calls.append(("parse", stage, system, user))
        self.schemas.append(schema)
        return _next(self._parse)

    def converse(self, stage: str, system: str, messages: list[dict], tools: list[dict]) -> Any:
        self.calls.append(("converse", stage, system, list(messages)))
        return _next(self._converse)


def tool_use_msg(*calls: tuple[str, dict]) -> SimpleNamespace:
    blocks = [
        SimpleNamespace(type="tool_use", id=f"toolu_{index}", name=name, input=tool_input)
        for index, (name, tool_input) in enumerate(calls, start=1)
    ]
    return SimpleNamespace(stop_reason="tool_use", content=blocks)


def text_msg(text: str) -> SimpleNamespace:
    return SimpleNamespace(stop_reason="end_turn", content=[SimpleNamespace(type="text", text=text)])


def api_response(stop_reason: str, parsed_output: Any = None, content: Any = ()) -> SimpleNamespace:
    return SimpleNamespace(
        model="claude-opus-5-6",
        stop_reason=stop_reason,
        content=list(content),
        parsed_output=parsed_output,
        usage=SimpleNamespace(input_tokens=120, output_tokens=40),
    )


class FakeAnthropic:
    """Duck-types the part of anthropic.Anthropic the wrapper uses: client.beta.messages."""

    def __init__(self, parse_results: Any = (), create_results: Any = ()) -> None:
        self._parse = list(parse_results)
        self._create = list(create_results)
        self.requests: list[dict[str, Any]] = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(parse=self._do_parse, create=self._do_create))

    def _do_parse(self, **kwargs: Any) -> Any:
        self.requests.append(kwargs)
        return _next(self._parse)

    def _do_create(self, **kwargs: Any) -> Any:
        self.requests.append(kwargs)
        return _next(self._create)
