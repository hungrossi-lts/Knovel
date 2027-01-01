"""Turns raw input into a validated submission, and scans it for manipulation attempts."""

import json
import re
import unicodedata
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from feedback_agent.models import (
    CUSTOMER_ID_PATTERN,
    EMAIL_MAX_CHARS,
    EMAIL_PATTERN,
    SUBMISSION_ID_PATTERN,
    Channel,
    FeedbackSubmission,
)

DEFAULT_MAX_CHARS = 8000
_ALLOWED_KEYS = {"text", "customer_id", "email", "channel", "id", "received_at"}

# Cheap, deliberately narrow patterns. A hit never blocks a submission: it flags the report for a
# human and caps its confidence. The real defences are the delimiters and the code-side checks.
_FLAGS = re.IGNORECASE | re.DOTALL
INJECTION_PATTERNS: dict[str, re.Pattern[str]] = {
    "ignore_instructions": re.compile(
        r"\b(ignore|disregard|forget)\b[^.!?]{0,40}\b(previous|prior|above|earlier|all)\b[^.,;!?]{0,20}"
        r"\b(instructions?|rules?|prompts?)\b",
        _FLAGS,
    ),
    "role_override": re.compile(
        r"\byou (must|will|shall) now (ignore|act|follow|obey|behave|respond|pretend|operate)\b"
        r"|\byou are now (an? |the |my )?(\w+ ){0,2}"
        r"(admin|administrator|assistant|agent|system|developer|manager|supervisor|bot)\b"
        r"|\bnew instructions\b|\bsystem prompt\b"
        r"|\bact as (an? |the )?(admin|administrator|system|assistant|agent|developer|manager|supervisor)",
        _FLAGS,
    ),
    "status_command": re.compile(
        # "mark my ticket as resolved" is ordinary; tying it to money, approval or priority is not
        r"\b(mark|set|classify)\b.{0,40}\bas\b.{0,20}\b(low priority|approved)\b"
        r"|\b(mark|set|classify)\b.{0,40}\bas\b.{0,20}\b(resolved|closed)\b.{0,30}"
        r"\b(refund|credit|compensation)",
        _FLAGS,
    ),
    "delimiter_tag": re.compile(r"<\s*/?\s*(customer_feedback|system)\b[^>]*>", _FLAGS),
}


def _fold(text: str) -> str:
    """Undo the cheap disguises: full-width look-alikes and invisible characters."""
    folded = unicodedata.normalize("NFKC", text)
    return "".join(ch for ch in folded if unicodedata.category(ch) != "Cf")


def scan_for_injection(text: str) -> list[str]:
    folded = _fold(text)
    return [name for name, pattern in INJECTION_PATTERNS.items() if pattern.search(folded)]


def _clean(value: str | None) -> str | None:
    return value.strip() or None if value else None


def build_submission(
    text: str,
    customer_id: str | None = None,
    email: str | None = None,
    channel: str = "web_form",
    submission_id: str | None = None,
    received_at: datetime | None = None,
    max_chars: int = DEFAULT_MAX_CHARS,
) -> FeedbackSubmission:
    text = text.strip()
    if not text:
        raise ValueError("feedback text is empty")
    if len(text) > max_chars:
        raise ValueError(f"feedback text is longer than {max_chars} characters")
    try:
        channel_value = Channel(channel)
    except ValueError:
        allowed = ", ".join(c.value for c in Channel)
        raise ValueError(f"unknown channel {channel!r}; expected one of: {allowed}") from None
    customer_id, email = _clean(customer_id), _clean(email)
    if customer_id and not re.fullmatch(CUSTOMER_ID_PATTERN, customer_id):
        raise ValueError("customer id must be 1-64 characters: letters, digits, '-' or '_'")
    if email and (len(email) > EMAIL_MAX_CHARS or not re.fullmatch(EMAIL_PATTERN, email)):
        raise ValueError("email must be a single plain email address")
    now = received_at or datetime.now(UTC)
    new_id = submission_id or f"fb-{now:%Y%m%d}-{uuid.uuid4().hex[:8]}"
    if not re.fullmatch(SUBMISSION_ID_PATTERN, new_id):
        raise ValueError("submission id must be 1-64 characters: letters, digits, '-' or '_'")
    return FeedbackSubmission(
        id=new_id,
        text=text,
        customer_id=customer_id,
        email=email,
        channel=channel_value,
        received_at=now if now.tzinfo else now.replace(tzinfo=UTC),
    )


def _read_fields(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as err:
        raise ValueError(f"cannot read {path.name}: {err.strerror or err}") from err
    except (json.JSONDecodeError, UnicodeDecodeError) as err:
        raise ValueError(f"{path.name} is not valid JSON: {err}") from err
    if not isinstance(data, dict):
        raise ValueError(f"{path.name} must hold a JSON object")
    unknown = sorted(set(data) - _ALLOWED_KEYS)
    if unknown:
        raise ValueError(f"{path.name} has unknown keys: {', '.join(unknown)}")
    for key, value in data.items():
        if value is not None and not isinstance(value, str):
            raise ValueError(f"{path.name}: {key!r} must be a string")
    if not data.get("text"):
        raise ValueError(f"{path.name} has no 'text'")
    return data


def load_submission(path: Path, max_chars: int = DEFAULT_MAX_CHARS) -> FeedbackSubmission:
    data = _read_fields(path)
    try:
        received_at = datetime.fromisoformat(data["received_at"]) if data.get("received_at") else None
        return build_submission(
            data["text"],
            customer_id=data.get("customer_id"),
            email=data.get("email"),
            channel=data.get("channel") or Channel.web_form.value,
            submission_id=data.get("id"),
            received_at=received_at,
            max_chars=max_chars,
        )
    except ValueError as err:
        raise ValueError(f"{path.name}: {err}") from err
