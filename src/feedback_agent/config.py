"""Run settings. Everything tunable lives here."""

import os
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_MODEL = "claude-opus-5-6"
MODEL_ENV_VAR = "FEEDBACK_AGENT_MODEL"


def _default_effort() -> dict[str, str]:
    return {"classify": "low", "gather": "medium", "report": "medium"}


@dataclass(frozen=True)
class Settings:
    model: str = DEFAULT_MODEL
    effort: dict[str, str] = field(default_factory=_default_effort)
    max_turns: int = 6
    max_text_chars: int = 8000
    max_tokens: int = 16000
    data_dir: Path = Path("data")
    runs_dir: Path = Path("runs")

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(model=os.environ.get(MODEL_ENV_VAR) or DEFAULT_MODEL)
