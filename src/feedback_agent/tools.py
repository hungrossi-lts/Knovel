"""The mock data sources and the four read-only tools the model can call."""

import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, StrictStr, ValidationError

from feedback_agent.evidence import EvidenceLog
from feedback_agent.models import Category
from feedback_agent.trace import Trace

MAX_POLICY_RESULTS = 3
CATEGORY_MATCH_BONUS = 2
_HISTORY_KEYS = ("tickets", "invoices")


class DataSourceError(Exception):
    """A data source could not be read."""


class DataStore:
    def __init__(self, data_dir: Path) -> None:
        self.customers: list[dict[str, Any]] = self._load(data_dir / "customers.json")
        self.guidelines: list[dict[str, Any]] = self._load(data_dir / "guidelines.json")
        self.policies: list[dict[str, Any]] = self._load(data_dir / "policies.json")

    @staticmethod
    def _load(path: Path) -> list[dict[str, Any]]:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as err:
            raise DataSourceError(f"cannot read data source {path.name}: {err}") from err


def _find_customer(store: DataStore, customer_id: str | None, email: str | None) -> dict[str, Any] | None:
    wanted_id = customer_id.strip().upper() if customer_id else None
    wanted_email = email.strip().lower() if email else None
    for customer in store.customers:
        if wanted_id and customer["source_id"].upper() == wanted_id:
            return customer
        if wanted_email and customer["email"].lower() == wanted_email:
            return customer
    return None


def lookup_customer(store: DataStore, customer_id: str | None, email: str | None) -> dict[str, Any]:
    customer = _find_customer(store, customer_id, email)
    if customer is None:
        return {"found": False}
    profile = {key: value for key, value in customer.items() if key not in _HISTORY_KEYS}
    return {"found": True, "customer": profile}


def get_customer_history(store: DataStore, customer_id: str) -> dict[str, Any]:
    customer = _find_customer(store, customer_id, None)
    if customer is None:
        return {"found": False}
    return {"found": True, "tickets": customer["tickets"], "invoices": customer["invoices"]}


def get_workflow_guideline(store: DataStore, category: str) -> dict[str, Any]:
    for guideline in store.guidelines:
        if guideline["category"] == category:
            return {"found": True, "guideline": guideline}
    return {"found": False}


def search_policies(store: DataStore, query: str, category: str | None) -> dict[str, Any]:
    tokens = set(re.findall(r"[a-z0-9]{3,}", query.lower()))
    scored: list[tuple[int, str, dict[str, Any]]] = []
    for policy in store.policies:
        haystack = f"{policy['title']} {policy['text']}".lower()
        score = sum(1 for token in tokens if token in haystack)
        if category and category in policy["categories"]:
            score += CATEGORY_MATCH_BONUS
        if score > 0:
            scored.append((score, policy["source_id"], policy))
    scored.sort(key=lambda item: (-item[0], item[1]))
    results = [
        {"source_id": policy["source_id"], "title": policy["title"], "text": policy["text"]}
        for _, _, policy in scored[:MAX_POLICY_RESULTS]
    ]
    return {"results": results}


class _Args(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _LookupCustomerArgs(_Args):
    customer_id: StrictStr | None
    email: StrictStr | None


class _CustomerHistoryArgs(_Args):
    customer_id: StrictStr


class _GuidelineArgs(_Args):
    category: StrictStr


class _SearchPoliciesArgs(_Args):
    query: StrictStr
    category: StrictStr | None


def _records_from(name: str, result: dict[str, Any]) -> list[dict[str, Any]]:
    if name == "lookup_customer":
        return [result["customer"]] if result.get("found") else []
    if name == "get_customer_history":
        return [*result.get("tickets", []), *result.get("invoices", [])]
    if name == "get_workflow_guideline":
        return [result["guideline"]] if result.get("found") else []
    return result.get("results", [])


_HANDLERS: dict[str, tuple[type[_Args], Callable[..., dict[str, Any]]]] = {
    "lookup_customer": (_LookupCustomerArgs, lookup_customer),
    "get_customer_history": (_CustomerHistoryArgs, get_customer_history),
    "get_workflow_guideline": (_GuidelineArgs, get_workflow_guideline),
    "search_policies": (_SearchPoliciesArgs, search_policies),
}

_NULLABLE_STRING = {"type": ["string", "null"]}
_CATEGORIES = ", ".join(category.value for category in Category)


def _tool(name: str, description: str, properties: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": name,
        "description": description,
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": properties,
            "required": list(properties),
            "additionalProperties": False,
        },
    }


TOOL_DEFINITIONS: list[dict[str, Any]] = [
    _tool(
        "lookup_customer",
        "Look up who the customer is: name, plan tier, account status and how long they have been a "
        "customer. Pass whichever identifier the submission carries and null for the other. Returns "
        "found=false when no record matches; that is an answer, not an error.",
        {
            "customer_id": {**_NULLABLE_STRING, "description": "Customer id such as CUST-1001, or null."},
            "email": {**_NULLABLE_STRING, "description": "Customer email address, or null."},
        },
    ),
    _tool(
        "get_customer_history",
        "Past support tickets and recent invoices for a known customer. Call this only when past "
        "tickets or invoices bear on the feedback, for example a billing complaint or a repeat "
        "problem. Praise and simple feature requests do not need it.",
        {"customer_id": {"type": "string", "description": "Customer id returned by lookup_customer."}},
    ),
    _tool(
        "get_workflow_guideline",
        "The CS team's standard operating procedure for one feedback category: the steps to follow "
        "and what triggers an escalation.",
        {"category": {"type": "string", "enum": [category.value for category in Category]}},
    ),
    _tool(
        "search_policies",
        "Search company policies (refunds, response times by tier, escalation, abusive conduct, "
        "goodwill credits, feature requests, account recovery, retention, privacy). Returns up to "
        "three best matches with their policy ids.",
        {
            "query": {"type": "string", "description": "Keywords describing the policy question."},
            "category": {
                **_NULLABLE_STRING,
                "description": f"Optional feedback category to favour, one of: {_CATEGORIES}; or null.",
            },
        },
    ),
]


@dataclass(frozen=True)
class ToolOutcome:
    content: str
    is_error: bool


def _describe(err: Exception) -> str:
    if isinstance(err, ValidationError):
        problems = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in err.errors())
        return f"invalid arguments: {problems}"
    return f"{type(err).__name__}: {err}"


class ToolBox:
    """Runs tool calls for the model, recording every attempt, result and failure."""

    def __init__(
        self,
        store: DataStore,
        evidence: EvidenceLog,
        trace: Trace,
        fail_tools: frozenset[str] = frozenset(),
    ) -> None:
        self.store = store
        self.evidence = evidence
        self.trace = trace
        self.fail_tools = fail_tools
        self.failures: list[str] = []
        self.customer_found: bool | None = None

    def run(self, name: str, tool_input: dict[str, Any]) -> ToolOutcome:
        self.evidence.record_attempt(name)
        started = time.monotonic()
        try:
            result = self._call(name, tool_input)
        except Exception as err:  # a failed tool goes back to the model; it must never end the run
            message = _describe(err)
            self.failures.append(name)
            self._trace(name, tool_input, started, ok=False, error=message)
            return ToolOutcome(content=message, is_error=True)
        self.evidence.add(name, _records_from(name, result))
        if name == "lookup_customer":
            self.customer_found = bool(result.get("found"))
        self._trace(name, tool_input, started, ok=True, output=result)
        return ToolOutcome(content=json.dumps(result, ensure_ascii=False), is_error=False)

    def _call(self, name: str, tool_input: dict[str, Any]) -> dict[str, Any]:
        if name in self.fail_tools:
            raise DataSourceError("injected fault")
        if name not in _HANDLERS:
            raise ValueError(f"unknown tool {name!r}")
        args_model, handler = _HANDLERS[name]
        args = args_model.model_validate(tool_input)
        return handler(self.store, **args.model_dump())

    def _trace(self, name: str, tool_input: dict[str, Any], started: float, **outcome: Any) -> None:
        duration_ms = round((time.monotonic() - started) * 1000)
        self.trace.event("tool_call", tool=name, input=tool_input, duration_ms=duration_ms, **outcome)
