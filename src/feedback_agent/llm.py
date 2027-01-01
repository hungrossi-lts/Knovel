"""The only module that talks to the model. Every failure leaves here as a StageError."""

import json
import time
from collections.abc import Callable
from typing import Any

import anthropic
from pydantic import BaseModel, ValidationError

from feedback_agent.config import Settings
from feedback_agent.trace import Trace

# Lets the API route a safety refusal to another model instead of failing the request.
FALLBACK_BETA = "server-side-fallback-2026-07-01"
ABNORMAL_STOPS = frozenset({"refusal", "max_tokens", "pause_turn"})
SCHEMA_FAILED = "schema_enforcement_failed"
STRUCTURED_ATTEMPTS = 2
_NO_CREDENTIALS_MARKER = "Could not resolve authentication method"
AUTH_REASON = "authentication failed: no working Claude credentials"


class StageError(Exception):
    """A stage could not get a usable answer from the model."""

    def __init__(self, stage: str, reason: str) -> None:
        super().__init__(f"{stage}: {reason}")
        self.stage = stage
        self.reason = reason


def make_client() -> anthropic.Anthropic:
    """Credentials come from the environment or an `ant auth login` profile, never from code."""
    return anthropic.Anthropic()


def _reasoning(response: Any) -> str:
    parts = [getattr(block, "thinking", "") for block in response.content if block.type == "thinking"]
    return "\n".join(part for part in parts if part)


class LLM:
    def __init__(
        self,
        client: Any,
        settings: Settings,
        trace: Trace,
        fail_stages: frozenset[str] = frozenset(),
    ) -> None:
        self.client = client
        self.settings = settings
        self.trace = trace
        self.fail_stages = fail_stages

    def parse[T: BaseModel](self, stage: str, system: str, user: str, schema: type[T]) -> T:
        """One structured-output call. A response that misses the schema is resent once."""
        messages = [{"role": "user", "content": user}]
        for _ in range(STRUCTURED_ATTEMPTS):
            try:
                response = self._send(
                    stage, self.client.beta.messages.parse, system, messages, output_format=schema
                )
            except (ValidationError, json.JSONDecodeError):
                continue  # the SDK could not parse the text as the schema; already traced
            if response.stop_reason != SCHEMA_FAILED and response.parsed_output is not None:
                return response.parsed_output
        raise StageError(stage, f"no valid structured output after {STRUCTURED_ATTEMPTS} attempts")

    def converse(self, stage: str, system: str, messages: list[dict], tools: list[dict]) -> Any:
        """One turn of a tool-calling conversation. The caller owns the loop."""
        return self._send(stage, self.client.beta.messages.create, system, messages, tools=tools)

    def _send(
        self, stage: str, call: Callable[..., Any], system: str, messages: list[dict], **extra: Any
    ) -> Any:
        if stage in self.fail_stages:
            raise self._failed(stage, "injected fault", time.monotonic())
        started = time.monotonic()
        try:
            response = call(
                model=self.settings.model,
                max_tokens=self.settings.max_tokens,
                system=system,
                messages=messages,
                betas=[FALLBACK_BETA],
                fallbacks="default",
                thinking={"type": "adaptive", "display": "summarized"},
                output_config={"effort": self.settings.effort[stage]},
                **extra,
            )
        except (ValidationError, json.JSONDecodeError) as err:
            self._failed(stage, f"unparseable structured output ({type(err).__name__})", started)
            raise
        except (anthropic.AuthenticationError, anthropic.PermissionDeniedError) as err:
            raise self._failed(stage, f"{AUTH_REASON} ({type(err).__name__})", started) from err
        except anthropic.AnthropicError as err:
            raise self._failed(stage, f"{type(err).__name__}: {err}", started) from err
        except TypeError as err:
            if _NO_CREDENTIALS_MARKER not in str(err):
                raise
            raise self._failed(stage, AUTH_REASON, started) from err
        self._record(stage, response, started)
        if response.stop_reason in ABNORMAL_STOPS:
            raise StageError(stage, f"stopped: {response.stop_reason}")
        return response

    def _record(self, stage: str, response: Any, started: float) -> None:
        self.trace.event(
            "llm_call",
            stage=stage,
            model=response.model,
            stop_reason=response.stop_reason,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
            duration_ms=round((time.monotonic() - started) * 1000),
            reasoning=_reasoning(response),
        )

    def _failed(self, stage: str, reason: str, started: float) -> StageError:
        duration_ms = round((time.monotonic() - started) * 1000)
        self.trace.event("llm_call", stage=stage, error=reason, duration_ms=duration_ms)
        return StageError(stage, reason)
