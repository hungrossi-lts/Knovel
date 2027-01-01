"""Stage 5: code, not the model, decides what the report may claim and how sure it may be."""

from dataclasses import dataclass

from feedback_agent.classify import is_ambiguous
from feedback_agent.evidence import EvidenceLog
from feedback_agent.gather import GatherResult
from feedback_agent.models import (
    Classification,
    Confidence,
    FeedbackSubmission,
    Flag,
    ReportDraft,
    SuggestedAction,
    Urgency,
)
from feedback_agent.tools import CUSTOMER_TOOLS, REFERENCE_TOOLS

# The most a report may claim when a flag is raised. A flag that is absent here sets no ceiling.
CONFIDENCE_CEILINGS: dict[Flag, tuple[Confidence, str]] = {
    Flag.ambiguous_classification: (Confidence.low, "The classifier could not settle on one category."),
    Flag.customer_not_found: (Confidence.medium, "The customer was looked up and not found."),
    Flag.missing_context: (Confidence.low, "A required source was never consulted."),
    Flag.tool_failure: (Confidence.low, "A tool call failed while gathering context."),
    Flag.ungrounded_reference: (
        Confidence.low,
        "The draft cited a source that was not retrieved; the citation was removed.",
    ),
    Flag.possible_prompt_injection: (
        Confidence.low,
        "The feedback contains text that looks like an attempt to instruct the agent.",
    ),
}


# What each report section is allowed to cite.
KIND = {"customer fact": "customer record", "reference": "guideline or policy"}


@dataclass(frozen=True)
class GroundingResult:
    draft: ReportDraft
    stripped_ids: list[str]
    notes: list[str]


def _clean_action(
    action: SuggestedAction, known: set[str], notes: list[str], stripped: list[str]
) -> SuggestedAction:
    kept = [source_id for source_id in action.source_ids if source_id in known]
    for source_id in action.source_ids:
        if source_id not in known:
            stripped.append(source_id)
            notes.append(
                f"Removed {source_id} from an action's sources: it was not among the retrieved sources."
            )
    # An action with no source left rests on judgement, whatever the model claimed.
    return action.model_copy(
        update={"source_ids": kept, "agent_judgement": action.agent_judgement or not kept}
    )


def _keep_grounded(items: list, allowed: set[str], what: str, notes: list[str], stripped: list[str]) -> list:
    kept = []
    for item in items:
        if item.source_id in allowed:
            kept.append(item)
            continue
        stripped.append(item.source_id)
        notes.append(f"Removed a {what} citing {item.source_id}: that is not a retrieved {KIND[what]}.")
    return kept


def validate_grounding(draft: ReportDraft, evidence: EvidenceLog, customer_known: bool) -> GroundingResult:
    """Return a cleaned copy of the draft in which every claim cites a retrieved source of the right kind."""
    notes: list[str] = []
    stripped: list[str] = []
    customer_ids = evidence.ids_from(CUSTOMER_TOOLS)
    facts = _keep_grounded(draft.customer_context, customer_ids, "customer fact", notes, stripped)
    if facts and not customer_known:
        notes.append("Removed the customer context: no customer record was found for this submission.")
        facts = []
    reference_ids = evidence.ids_from(REFERENCE_TOOLS)
    references = _keep_grounded(draft.references, reference_ids, "reference", notes, stripped)
    known = evidence.ids()
    actions = [_clean_action(action, known, notes, stripped) for action in draft.suggested_actions]
    cleaned = draft.model_copy(
        update={"customer_context": facts, "references": references, "suggested_actions": actions}
    )
    return GroundingResult(draft=cleaned, stripped_ids=list(dict.fromkeys(stripped)), notes=notes)


def settle_urgency(classified: Urgency, drafted: Urgency) -> Urgency:
    """The report stage has seen more context, so it may raise urgency. It may not lower it."""
    return max(classified, drafted, key=lambda urgency: urgency.rank)


def collect_flags(
    classification: Classification,
    gather: GatherResult,
    injection_hits: list[str],
    grounding: GroundingResult,
    submission: FeedbackSubmission,
) -> list[Flag]:
    raised = {
        Flag.ambiguous_classification: is_ambiguous(classification),
        Flag.customer_not_found: gather.customer_found is False,
        Flag.anonymous_submission: not (submission.customer_id or submission.email),
        Flag.missing_context: bool(gather.missing_sources),
        Flag.tool_failure: bool(gather.tool_failures),
        Flag.ungrounded_reference: bool(grounding.stripped_ids),
        Flag.possible_prompt_injection: bool(injection_hits or gather.denied_tools),
    }
    return [flag for flag in Flag if raised[flag]]


def final_confidence(model_confidence: Confidence, flags: list[Flag]) -> tuple[Confidence, list[str]]:
    """The lower of the model's own rating and the strictest ceiling any flag sets."""
    confidence = model_confidence
    reasons: list[str] = []
    for flag in flags:
        if flag not in CONFIDENCE_CEILINGS:
            continue
        ceiling, reason = CONFIDENCE_CEILINGS[flag]
        if ceiling.rank < model_confidence.rank:
            reasons.append(reason)
        confidence = min(confidence, ceiling, key=lambda level: level.rank)
    return confidence, reasons
