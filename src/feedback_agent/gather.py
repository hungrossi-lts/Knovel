"""Stage 3: a bounded tool-calling loop. The model picks the calls; code bounds and checks them."""

from dataclasses import dataclass, field
from typing import Any

from feedback_agent.llm import SCHEMA_FAILED
from feedback_agent.models import Classification, FeedbackSubmission
from feedback_agent.prompts import GATHER_SYSTEM, coverage_nudge, gather_user
from feedback_agent.tools import SOURCE_TOOLS, TOOL_DEFINITIONS, ToolBox

__all__ = ["SOURCE_TOOLS", "GatherResult", "gather_context", "required_sources"]

DEFAULT_MAX_TURNS = 6


@dataclass(frozen=True)
class GatherResult:
    notes: str
    turns: int
    missing_sources: list[str]
    tool_failures: list[str]
    customer_found: bool | None
    denied_tools: list[str] = field(default_factory=list)
    nudged: bool = False
    capped: bool = False


def required_sources(submission: FeedbackSubmission) -> set[str]:
    required = {"guideline", "policy"}
    if submission.customer_id or submission.email:
        required.add("customer")
    return required


def _missing(required: set[str], toolbox: ToolBox) -> list[str]:
    attempted = toolbox.evidence.attempted()
    return sorted(source for source in required if SOURCE_TOOLS[source] not in attempted)


def _run_tools(toolbox: ToolBox, calls: list[Any]) -> list[dict[str, Any]]:
    """Run every call of one assistant turn; the results go back together in one message."""
    results = []
    for call in calls:
        outcome = toolbox.run(call.name, call.input)
        results.append(
            {
                "type": "tool_result",
                "tool_use_id": call.id,
                "content": outcome.content,
                "is_error": outcome.is_error,
            }
        )
    return results


def _text(response: Any) -> str:
    return "\n".join(block.text for block in response.content if block.type == "text").strip()


def gather_context(
    llm: Any,
    toolbox: ToolBox,
    submission: FeedbackSubmission,
    classification: Classification,
    max_turns: int = DEFAULT_MAX_TURNS,
) -> GatherResult:
    required = required_sources(submission)
    messages: list[dict[str, Any]] = [{"role": "user", "content": gather_user(submission, classification)}]
    notes, turns, nudged, capped = "", 0, False, False
    while turns < max_turns:
        response = llm.converse("gather", GATHER_SYSTEM, messages, TOOL_DEFINITIONS)
        turns += 1
        if response.stop_reason == SCHEMA_FAILED:
            continue  # discard the whole response and ask again; none of its tool calls may run
        messages.append({"role": "assistant", "content": response.content})
        calls = [block for block in response.content if block.type == "tool_use"]
        if response.stop_reason == "tool_use" and calls:
            messages.append({"role": "user", "content": _run_tools(toolbox, calls)})
            continue
        notes = _text(response)
        missing = _missing(required, toolbox)
        if not missing or nudged:
            break
        messages.append({"role": "user", "content": coverage_nudge(missing)})
        nudged = True
    else:
        capped = True  # the turn limit ended the loop, not the model
    return GatherResult(
        notes=notes,
        turns=turns,
        missing_sources=_missing(required, toolbox),
        tool_failures=list(toolbox.failures),
        customer_found=toolbox.customer_found,
        denied_tools=list(toolbox.denials),
        nudged=nudged,
        capped=capped,
    )
