"""Stage 3: a bounded tool-calling loop. The model picks the calls; code bounds and checks them."""

from dataclasses import dataclass, field
from typing import Any

from feedback_agent.llm import SCHEMA_FAILED
from feedback_agent.models import Category, Classification, FeedbackSubmission
from feedback_agent.prompts import GATHER_SYSTEM, coverage_nudge, gather_user
from feedback_agent.tools import SOURCE_TOOLS, TOOL_DEFINITIONS, ToolBox

__all__ = ["SOURCE_TOOLS", "GatherResult", "gather_context", "required_sources", "uncovered"]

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


def _covered(source: str, toolbox: ToolBox, category: Category) -> bool:
    """Whether the source was actually retrieved. Calling its tool is not enough."""
    if source == "customer":
        return toolbox.customer_found is not None  # the lookup answered; "no such customer" is an answer
    if source == "guideline":
        guidelines = toolbox.evidence.records_from({SOURCE_TOOLS["guideline"]})
        return any(record.get("category") == category.value for record in guidelines)
    # A policy counts only when the company's own tagging says it applies to this category: the search
    # also returns policies for whatever category the model asked about, which may not be this one.
    applicable = {p["source_id"] for p in toolbox.store.policies if category.value in p["categories"]}
    if applicable:
        return bool(applicable & toolbox.evidence.ids_from({SOURCE_TOOLS["policy"]}))
    # The company has no policy for this category (praise, in the sample data). A search that ran is
    # then the answer; pushing for more would only fetch an irrelevant policy.
    return SOURCE_TOOLS["policy"] in toolbox.evidence.attempted()


def _missing(required: set[str], toolbox: ToolBox, category: Category) -> list[str]:
    """Required sources the run still lacks. A source whose tool errored is left out here:
    the tool_failure flag reports it, and asking the model to retry a broken tool helps nobody."""
    failed = {source for source, tool in SOURCE_TOOLS.items() if tool in toolbox.failures}
    return sorted(source for source in required - failed if not _covered(source, toolbox, category))


def uncovered(toolbox: ToolBox, submission: FeedbackSubmission, category: Category) -> list[str]:
    """Required sources the run lacks for the given category, so coverage can be checked again
    when the report settles on a category other than the classifier's."""
    return _missing(required_sources(submission), toolbox, category)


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
        missing = _missing(required, toolbox, classification.category)
        if not missing or nudged:
            break
        messages.append({"role": "user", "content": coverage_nudge(missing, classification.category)})
        nudged = True
    else:
        capped = True  # the turn limit ended the loop, not the model
    return GatherResult(
        notes=notes,
        turns=turns,
        missing_sources=_missing(required, toolbox, classification.category),
        tool_failures=list(toolbox.failures),
        customer_found=toolbox.customer_found,
        denied_tools=list(toolbox.denials),
        nudged=nudged,
        capped=capped,
    )
