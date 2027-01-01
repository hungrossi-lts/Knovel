"""The fixed order of stages. The model works inside the stages; it never decides the order."""

from dataclasses import dataclass
from typing import Any

from feedback_agent.classify import classify, is_ambiguous
from feedback_agent.config import Settings
from feedback_agent.evidence import EvidenceLog
from feedback_agent.gather import GatherResult, gather_context, uncovered
from feedback_agent.grounding import (
    TURN_CAP_REASON,
    GroundingResult,
    category_change_reasons,
    collect_flags,
    final_confidence,
    injection_reasons,
    missing_reasons,
    settle_urgency,
    validate_grounding,
)
from feedback_agent.intake import scan_for_injection
from feedback_agent.llm import StageError
from feedback_agent.models import (
    Category,
    Classification,
    Confidence,
    FeedbackReport,
    FeedbackSubmission,
    Flag,
    ReportDraft,
    ReportStatus,
)
from feedback_agent.prompts import prompt_version
from feedback_agent.report import write_report
from feedback_agent.tools import DataStore, ToolBox
from feedback_agent.trace import Trace

DEGRADED_SUMMARY = (
    "Automatic triage failed at the {stage} stage; the original feedback is attached for manual handling."
)


@dataclass
class _Progress:
    """What a run has established so far, kept so a failed run can still report it."""

    classification: Classification | None = None
    toolbox: ToolBox | None = None


def run_pipeline(
    submission: FeedbackSubmission,
    llm: Any,
    store: DataStore,
    trace: Trace,
    settings: Settings,
    fail_tools: frozenset[str] = frozenset(),
) -> FeedbackReport:
    """Triage one submission. Always returns a report; a failed stage yields a degraded one."""
    injection_hits = _injection_hits(submission)
    trace.event("run_start", model=settings.model, prompt_version=prompt_version())
    trace.event(
        "intake",
        submission_id=submission.id,
        channel=submission.channel.value,
        has_customer_identifier=bool(submission.customer_id or submission.email),
        chars=len(submission.text),
        injection_patterns=injection_hits,
        **_follow_up_fields(submission),
    )
    progress = _Progress()
    try:
        report = _triage(submission, llm, store, trace, settings, fail_tools, injection_hits, progress)
    except StageError as err:
        trace.event("error", stage=err.stage, reason=err.reason)
        report = _degraded(submission, progress, injection_hits, err, trace)
    trace.event(
        "run_summary",
        status=report.status.value,
        category=report.category.value if report.category else None,
        urgency=report.urgency.value if report.urgency else None,
        confidence=report.confidence.value,
        flags=[flag.value for flag in report.flags],
        **trace.totals(),
    )
    return report


def _injection_hits(submission: FeedbackSubmission) -> list[str]:
    """Patterns found in any text carried into the prompts: the feedback, every later reply, and
    the questions asked, which may have been drafted by the model from the customer's own words."""
    conversation = [text for asked in submission.clarifications for text in (asked.question, asked.answer)]
    texts = [submission.text, *conversation]
    return list(dict.fromkeys(hit for text in texts for hit in scan_for_injection(text)))


def _follow_up_fields(submission: FeedbackSubmission) -> dict[str, Any]:
    if not submission.follow_up_of:
        return {}
    return {"follow_up_of": submission.follow_up_of, "clarifications": len(submission.clarifications)}


def _triage(
    submission: FeedbackSubmission,
    llm: Any,
    store: DataStore,
    trace: Trace,
    settings: Settings,
    fail_tools: frozenset[str],
    injection_hits: list[str],
    progress: _Progress,
) -> FeedbackReport:
    with trace.stage("classify"):
        classification = classify(llm, submission)
    progress.classification = classification
    trace.event("classification", **classification.model_dump(mode="json", exclude_none=True))

    evidence = EvidenceLog()
    toolbox = ToolBox(
        store, evidence, trace, fail_tools, customer_id=submission.customer_id, email=submission.email
    )
    progress.toolbox = toolbox
    with trace.stage("gather"):
        gather = gather_context(llm, toolbox, submission, classification, settings.max_turns)
    trace.event(
        "gather_result",
        turns=gather.turns,
        nudged=gather.nudged,
        capped=gather.capped,
        missing_sources=gather.missing_sources,
        notes=gather.notes,
    )
    with trace.stage("report"):
        draft = write_report(llm, submission, classification, evidence, gather)
    with trace.stage("validate"):
        # Customer facts are dropped only when the lookup ran and found nobody, not when it failed.
        grounding = validate_grounding(draft, evidence, customer_known=gather.customer_found is not False)
        # Context was gathered for the classifier's category. If the report settled on another one,
        # check coverage again for that category, so the change cannot pass without its own sources.
        category_gaps = _category_gaps(toolbox, submission, gather, draft.category, classification.category)
        flags = collect_flags(classification, gather, injection_hits, grounding, submission, category_gaps)
        specific = {Flag.possible_prompt_injection: injection_reasons(injection_hits, gather.denied_tools)}
        gaps = missing_reasons(gather.missing_sources, classification.category)
        gaps += category_change_reasons(category_gaps, classification.category, draft.category)
        if gaps or gather.capped:
            specific[Flag.missing_context] = gaps + ([TURN_CAP_REASON] if gather.capped else [])
        confidence, reasons = final_confidence(grounding.draft.confidence, flags, specific)
        trace.event(
            "validation",
            ok=not grounding.stripped_ids,
            stripped_ids=grounding.stripped_ids,
            notes=grounding.notes,
            category=draft.category.value,
            classifier_category=classification.category.value,
            category_gaps=category_gaps,
            model_confidence=draft.confidence.value,
            final_confidence=confidence.value,
        )
        _trace_flags(trace, flags)

    return _assemble(submission, classification, grounding, flags, confidence, reasons)


def _category_gaps(
    toolbox: ToolBox,
    submission: FeedbackSubmission,
    gather: GatherResult,
    final: Category,
    classified: Category,
) -> list[str]:
    """Sources the report's own category lacks, beyond those already reported as missing."""
    if final == classified:
        return []
    return [
        source for source in uncovered(toolbox, submission, final) if source not in gather.missing_sources
    ]


def _assemble(
    submission: FeedbackSubmission,
    classification: Classification,
    grounding: GroundingResult,
    flags: list[Flag],
    confidence: Confidence,
    reasons: list[str],
) -> FeedbackReport:
    """Build the saved report from the cleaned draft and what code decided about it."""
    clean = grounding.draft
    urgency = settle_urgency(classification.urgency, clean.urgency)
    raised = urgency.rank > classification.urgency.rank
    questions = list(clean.open_questions)
    if classification.clarifying_question and classification.clarifying_question not in questions:
        questions.append(classification.clarifying_question)
    return FeedbackReport(
        submission=submission,
        status=ReportStatus.pending_review,
        classification=classification,
        summary=clean.summary,
        category=clean.category,
        urgency=urgency,
        urgency_change_reason=clean.urgency_change_reason if raised else None,
        customer_context=clean.customer_context,
        references=clean.references,
        suggested_actions=clean.suggested_actions,
        confidence=confidence,
        confidence_reasons=[_own_rating(clean), *reasons, *grounding.notes],
        flags=flags,
        open_questions=questions,
    )


def _own_rating(draft: ReportDraft) -> str:
    """The model's own confidence and its reason, so a report never shows a rating with no reason."""
    rating = f"The model rated its own confidence {draft.confidence}"
    reason = " ".join(draft.confidence_reason.split())
    return f"{rating}: {reason}" if reason else f"{rating}."


def _trace_flags(trace: Trace, flags: list[Flag]) -> None:
    for flag in flags:
        trace.event("flag", flag=flag.value)


def _degraded(
    submission: FeedbackSubmission,
    progress: _Progress,
    injection_hits: list[str],
    err: StageError,
    trace: Trace,
) -> FeedbackReport:
    """What a human gets when a stage fails: the feedback, what is known so far, and why it stopped."""
    classification, toolbox = progress.classification, progress.toolbox
    anonymous = not (submission.customer_id or submission.email)
    raised = {
        Flag.ambiguous_classification: classification is not None and is_ambiguous(classification),
        Flag.customer_not_found: toolbox is not None and toolbox.customer_found is False and not anonymous,
        Flag.anonymous_submission: anonymous,
        Flag.tool_failure: toolbox is not None and bool(toolbox.failures),
        Flag.possible_prompt_injection: bool(injection_hits or (toolbox and toolbox.denials)),
    }
    flags = [flag for flag in Flag if raised.get(flag)]
    _trace_flags(trace, flags)
    return FeedbackReport(
        submission=submission,
        status=ReportStatus.needs_manual_triage,
        classification=classification,
        summary=DEGRADED_SUMMARY.format(stage=err.stage),
        category=classification.category if classification else None,
        urgency=classification.urgency if classification else None,
        confidence=Confidence.low,
        confidence_reasons=[f"{err.stage} failed: {err.reason}"],
        flags=flags,
        error=str(err),
    )
