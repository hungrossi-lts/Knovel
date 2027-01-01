"""Stage 2: one structured call that labels the feedback."""

from typing import Any

from feedback_agent.models import Classification, Confidence, FeedbackSubmission
from feedback_agent.prompts import CLASSIFY_SYSTEM, classify_user


def classify(llm: Any, submission: FeedbackSubmission) -> Classification:
    return llm.parse("classify", CLASSIFY_SYSTEM, classify_user(submission), Classification)


def is_ambiguous(classification: Classification) -> bool:
    """The classifier could not settle on one category, or did not trust its own answer."""
    return classification.confidence is Confidence.low or classification.secondary_category is not None
