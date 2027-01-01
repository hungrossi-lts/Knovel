"""The fixed order of stages. The model works inside the stages; it never decides the order."""

from typing import Any

from feedback_agent.classify import classify, is_ambiguous
from feedback_agent.config import Settings
from feedback_agent.evidence import EvidenceLog
from feedback_agent.gather import gather_context
from feedback_agent.grounding import collect_flags, final_confidence, settle_urgency, validate_grounding
from feedback_agent.intake import scan_for_injection
from feedback_agent.llm import StageError
from feedback_agent.models import (
    Classification,
    Confidence,
    FeedbackReport,
    FeedbackSubmission,
    Flag,
    ReportStatus,
)
from feedback_agent.report import write_report
from feedback_agent.tools import DataStore, ToolBox
from feedback_agent.trace import Trace

DEGRADED_SUMMARY = (
    "Automatic triage failed at the {stage} stage; the original feedback is attached for manual handling."
)


def run_pipeline(
    submission: FeedbackSubmission,
    llm: Any,
    store: DataStore,
    trace: Trace,
    settings: Settings,
    fail_tools: frozenset[str] = frozenset(),
) -> FeedbackReport:
    """Triage one submission. Always returns a report; a failed stage yields a degraded one."""
    injection_hits = scan_for_injection(submission.text)
    trace.event(
        "intake",
        submission_id=submission.id,
        channel=submission.channel.value,
        has_customer_identifier=bool(submission.customer_id or submission.email),
        chars=len(submission.text),
        injection_patterns=injection_hits,
    )
    done: dict[str, Classification] = {}
    try:
        return _triage(submission, llm, store, trace, settings, fail_tools, injection_hits, done)
    except StageError as err:
        trace.event("error", stage=err.stage, reason=err.reason)
        return _degraded(submission, done.get("classification"), injection_hits, err, trace)


def _triage(
    submission: FeedbackSubmission,
    llm: Any,
    store: DataStore,
    trace: Trace,
    settings: Settings,
    fail_tools: frozenset[str],
    injection_hits: list[str],
    done: dict[str, Classification],
) -> FeedbackReport:
    with trace.stage("classify"):
        classification = classify(llm, submission)
    done["classification"] = classification
    trace.event("classification", **classification.model_dump(mode="json", exclude_none=True))

    evidence = EvidenceLog()
    toolbox = ToolBox(
        store, evidence, trace, fail_tools, customer_id=submission.customer_id, email=submission.email
    )
    with trace.stage("gather"):
        gather = gather_context(llm, toolbox, submission, classification, settings.max_turns)
    with trace.stage("report"):
        draft = write_report(llm, submission, classification, evidence, gather)
    with trace.stage("validate"):
        grounding = validate_grounding(draft, evidence, customer_known=gather.customer_found is True)
        flags = collect_flags(classification, gather, injection_hits, grounding, submission)
        confidence, reasons = final_confidence(grounding.draft.confidence, flags)
        trace.event(
            "validation",
            ok=not grounding.stripped_ids,
            stripped_ids=grounding.stripped_ids,
            notes=grounding.notes,
            model_confidence=draft.confidence.value,
            final_confidence=confidence.value,
        )
        _trace_flags(trace, flags)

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
        confidence_reasons=[*reasons, *grounding.notes],
        flags=flags,
        open_questions=questions,
    )


def _trace_flags(trace: Trace, flags: list[Flag]) -> None:
    for flag in flags:
        trace.event("flag", flag=flag.value)


def _degraded(
    submission: FeedbackSubmission,
    classification: Classification | None,
    injection_hits: list[str],
    err: StageError,
    trace: Trace,
) -> FeedbackReport:
    """What a human gets when a stage fails: the feedback, what is known so far, and why it stopped."""
    raised = {
        Flag.ambiguous_classification: classification is not None and is_ambiguous(classification),
        Flag.anonymous_submission: not (submission.customer_id or submission.email),
        Flag.possible_prompt_injection: bool(injection_hits),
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
