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
# The three sources the brief names, and the tool that consults each.
SOURCE_TOOLS = {
    "customer": "lookup_customer",
    "guideline": "get_workflow_guideline",
    "policy": "search_policies",
}
CATEGORY_MATCH_BONUS = 2
CUSTOMER_TOOLS = frozenset({"lookup_customer", "get_customer_history"})
REFERENCE_TOOLS = frozenset({"get_workflow_guideline", "search_policies"})
_HISTORY_KEYS = ("tickets", "invoices")
IDENTIFIER_MISMATCH = "customer_id and email do not match the same record"
OUT_OF_SCOPE = (
    "Denied: customer tools are limited to the customer who submitted this feedback, "
    "identified by the submission's own customer_id or email."
)


class DataSourceError(Exception):
    """A data source could not be read."""


class ScopeError(Exception):
    """The model asked about a customer other than the one who submitted the feedback."""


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


def _norm_id(value: str | None) -> str | None:
    return value.strip().upper() if value and value.strip() else None


def _norm_email(value: str | None) -> str | None:
    return value.strip().lower() if value and value.strip() else None


def _matches(customer: dict[str, Any], wanted_id: str | None, wanted_email: str | None) -> bool:
    id_ok = wanted_id is None or customer["source_id"].upper() == wanted_id
    email_ok = wanted_email is None or customer["email"].lower() == wanted_email
    return id_ok and email_ok


def lookup_customer(store: DataStore, customer_id: str | None, email: str | None) -> dict[str, Any]:
    """Find one customer. When both identifiers are given they must name the same record."""
    wanted_id, wanted_email = _norm_id(customer_id), _norm_email(email)
    if wanted_id is None and wanted_email is None:
        return {"found": False}
    for customer in store.customers:
        if _matches(customer, wanted_id, wanted_email):
            profile = {key: value for key, value in customer.items() if key not in _HISTORY_KEYS}
            return {"found": True, "customer": profile}
    if wanted_id and wanted_email:
        partial = any(
            _matches(c, wanted_id, None) or _matches(c, None, wanted_email) for c in store.customers
        )
        if partial:
            return {"found": False, "reason": IDENTIFIER_MISMATCH}
    return {"found": False}


def get_customer_history(store: DataStore, customer_id: str) -> dict[str, Any]:
    wanted_id = _norm_id(customer_id)
    for customer in store.customers:
        if wanted_id and _matches(customer, wanted_id, None):
            return {"found": True, "tickets": customer["tickets"], "invoices": customer["invoices"]}
    return {"found": False}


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
    """Runs tool calls for the model, recording every attempt, result and failure.

    The model reads untrusted feedback text, so it does not get to choose whose record it reads.
    The submitter is resolved once, here, from every identifier the submission carries; customer
    tools answer for that record and no other, whatever arguments the model sends.
    """

    def __init__(
        self,
        store: DataStore,
        evidence: EvidenceLog,
        trace: Trace,
        fail_tools: frozenset[str] = frozenset(),
        *,
        customer_id: str | None = None,
        email: str | None = None,
    ) -> None:
        self.store = store
        self.evidence = evidence
        self.trace = trace
        self.fail_tools = fail_tools
        self.failures: list[str] = []
        self.denials: list[str] = []
        self.customer_found: bool | None = None
        self._allowed_id = _norm_id(customer_id)
        self._allowed_email = _norm_email(email)
        self._subject = lookup_customer(store, customer_id, email)
        found = self._subject.get("found")
        record = self._subject["customer"] if found else None
        self._subject_id: str | None = _norm_id(record["source_id"]) if record else None
        # The submitter may be named by what the submission carried or by the record it resolved to.
        self._own_ids = {self._allowed_id, self._subject_id} - {None}
        self._own_emails = {self._allowed_email, _norm_email(record["email"]) if record else None} - {None}

    def run(self, name: str, tool_input: dict[str, Any]) -> ToolOutcome:
        self.evidence.record_attempt(name)
        started = time.monotonic()
        try:
            result = self._call(name, tool_input)
        except ScopeError as err:
            self.denials.append(name)
            self._trace(name, tool_input, started, ok=False, denied=True, error=str(err))
            return ToolOutcome(content=str(err), is_error=True)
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
        args = args_model.model_validate(tool_input).model_dump()
        self._check_scope(name, args)
        if name == "lookup_customer":
            return self._subject
        if name == "get_customer_history" and self._subject_id is None:
            return {"found": False}  # the submitter's own identifier, which matches no record
        return handler(self.store, **args)

    def _check_scope(self, name: str, args: dict[str, Any]) -> None:
        if name == "lookup_customer":
            asked_id, asked_email = _norm_id(args["customer_id"]), _norm_email(args["email"])
            if (asked_id and asked_id not in self._own_ids) or (
                asked_email and asked_email not in self._own_emails
            ):
                raise ScopeError(OUT_OF_SCOPE)
        if name == "get_customer_history" and _norm_id(args["customer_id"]) not in self._own_ids:
            raise ScopeError(OUT_OF_SCOPE)

    def _trace(self, name: str, tool_input: dict[str, Any], started: float, **outcome: Any) -> None:
        duration_ms = round((time.monotonic() - started) * 1000)
        self.trace.event("tool_call", tool=name, input=tool_input, duration_ms=duration_ms, **outcome)
