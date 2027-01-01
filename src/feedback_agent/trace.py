"""An ordered record of what a run did, shown live and saved beside the report."""

import json
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, TextIO

_MAX_VALUE_CHARS = 400

# The whole vocabulary of the trace: every kind of event and the keys it may carry. A test runs
# the pipeline and fails on any key that is not declared here, so the format cannot drift.
COMMON_KEYS = frozenset({"run_id", "seq", "at", "kind"})
VOCABULARY: dict[str, frozenset[str]] = {
    "run_start": frozenset({"model", "prompt_version"}),
    "intake": frozenset(
        {
            "submission_id",
            "channel",
            "has_customer_identifier",
            "chars",
            "injection_patterns",
            "follow_up_of",
            "clarifications",
        }
    ),
    "stage_start": frozenset({"stage"}),
    "stage_end": frozenset({"stage", "ok", "duration_ms"}),
    "llm_call": frozenset(
        {
            "stage",
            "model",
            "stop_reason",
            "input_tokens",
            "output_tokens",
            "duration_ms",
            "reasoning",
            "error",
        }
    ),
    "classification": frozenset(
        {
            "category",
            "secondary_category",
            "urgency",
            "sentiment",
            "confidence",
            "rationale",
            "clarifying_question",
        }
    ),
    "tool_call": frozenset({"tool", "input", "duration_ms", "ok", "output", "error", "denied"}),
    "gather_result": frozenset({"turns", "nudged", "capped", "missing_sources", "notes"}),
    "validation": frozenset(
        {
            "ok",
            "stripped_ids",
            "notes",
            "category",
            "classifier_category",
            "category_gaps",
            "model_confidence",
            "final_confidence",
        }
    ),
    "flag": frozenset({"flag"}),
    "error": frozenset({"stage", "reason"}),
    "run_summary": frozenset(
        {
            "status",
            "category",
            "urgency",
            "confidence",
            "flags",
            "llm_calls",
            "tool_calls",
            "tool_errors",
            "input_tokens",
            "output_tokens",
            "duration_ms",
        }
    ),
}


def _shorten(value: Any) -> str:
    text = value if isinstance(value, str) else json.dumps(value, default=str, ensure_ascii=False)
    text = " ".join(text.split())
    return text if len(text) <= _MAX_VALUE_CHARS else text[: _MAX_VALUE_CHARS - 1] + "…"


def _format(event: dict[str, Any]) -> str:
    details = "  ".join(
        f"{key}={_shorten(value)}"
        for key, value in event.items()
        if key not in COMMON_KEYS and value not in (None, "", [], {})
    )
    return visible(f"[{event['seq']:02d}] {event['kind']:<11} {details}".rstrip())


# Zero-width joiners hold emoji and several scripts together and cannot drive a terminal.
_HARMLESS_INVISIBLES = frozenset("\u200c\u200d")


def visible(line: str) -> str:
    """One line of untrusted text made safe to show: control, escape and text-direction characters
    are written out as visible escapes, so they can neither drive a terminal nor reorder text."""
    return "".join(
        c if c.isprintable() or c in _HARMLESS_INVISIBLES else c.encode("unicode_escape").decode("ascii")
        for c in line
    )


class Trace:
    def __init__(self, run_id: str, echo: bool = True, stream: TextIO | None = None) -> None:
        self.run_id = run_id
        self.events: list[dict[str, Any]] = []
        self._echo = echo
        self._stream = stream if stream is not None else sys.stderr
        self._started = time.monotonic()

    def event(self, kind: str, **data: Any) -> None:
        record = {
            "run_id": self.run_id,
            "seq": len(self.events) + 1,
            "at": datetime.now(UTC).isoformat(timespec="milliseconds"),
            "kind": kind,
            **data,
        }
        self.events.append(record)
        if self._echo:
            self._stream.write(_format(record) + "\n")

    @contextmanager
    def stage(self, name: str) -> Iterator[None]:
        started = time.monotonic()
        self.event("stage_start", stage=name)
        ok = False
        try:
            yield
            ok = True
        finally:
            duration_ms = round((time.monotonic() - started) * 1000)
            self.event("stage_end", stage=name, ok=ok, duration_ms=duration_ms)

    def totals(self) -> dict[str, int]:
        """What the run cost so far, added up from its own model-call and tool-call records."""
        llm_calls = [event for event in self.events if event["kind"] == "llm_call"]
        tool_calls = [event for event in self.events if event["kind"] == "tool_call"]
        return {
            "llm_calls": len(llm_calls),
            "tool_calls": len(tool_calls),
            "tool_errors": sum(1 for event in tool_calls if not event.get("ok")),
            "input_tokens": sum(event.get("input_tokens") or 0 for event in llm_calls),
            "output_tokens": sum(event.get("output_tokens") or 0 for event in llm_calls),
            "duration_ms": round((time.monotonic() - self._started) * 1000),
        }

    def render_text(self) -> str:
        return "\n".join(_format(event) for event in self.events) + "\n"

    def save(self, directory: Path) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        lines = [json.dumps(event, default=str, ensure_ascii=False) for event in self.events]
        (directory / "trace.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
        (directory / "trace.txt").write_text(self.render_text(), encoding="utf-8")
