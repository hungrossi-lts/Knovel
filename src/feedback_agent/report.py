"""Stage 4: one structured call that drafts the report from the retrieved evidence."""

from typing import Any

from feedback_agent.evidence import EvidenceLog
from feedback_agent.gather import GatherResult
from feedback_agent.models import Classification, FeedbackSubmission, ReportDraft
from feedback_agent.prompts import REPORT_SYSTEM, report_user


def write_report(
    llm: Any,
    submission: FeedbackSubmission,
    classification: Classification,
    evidence: EvidenceLog,
    gather: GatherResult,
) -> ReportDraft:
    user = report_user(submission, classification, evidence.as_prompt_block(), gather.notes)
    return llm.parse("report", REPORT_SYSTEM, user, ReportDraft)
