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


def _shorten(value: Any) -> str:
    text = value if isinstance(value, str) else json.dumps(value, default=str, ensure_ascii=False)
    text = " ".join(text.split())
    return text if len(text) <= _MAX_VALUE_CHARS else text[: _MAX_VALUE_CHARS - 1] + "…"


def _format(event: dict[str, Any]) -> str:
    details = "  ".join(
        f"{key}={_shorten(value)}"
        for key, value in event.items()
        if key not in {"seq", "at", "kind"} and value not in (None, "", [], {})
    )
    return _visible(f"[{event['seq']:02d}] {event['kind']:<11} {details}".rstrip())


def _visible(text: str) -> str:
    """Escape control and invisible characters so untrusted text cannot drive a terminal."""
    return "".join(c if c.isprintable() else c.encode("unicode_escape").decode("ascii") for c in text)


class Trace:
    def __init__(self, run_id: str, echo: bool = True, stream: TextIO | None = None) -> None:
        self.run_id = run_id
        self.events: list[dict[str, Any]] = []
        self._echo = echo
        self._stream = stream if stream is not None else sys.stderr

    def event(self, kind: str, **data: Any) -> None:
        record = {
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

    def render_text(self) -> str:
        return "\n".join(_format(event) for event in self.events) + "\n"

    def save(self, directory: Path) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        lines = [json.dumps(event, default=str, ensure_ascii=False) for event in self.events]
        (directory / "trace.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
        (directory / "trace.txt").write_text(self.render_text(), encoding="utf-8")
