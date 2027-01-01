"""Enums and data models shared by every stage."""

from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class Category(StrEnum):
    bug_report = "bug_report"
    billing_issue = "billing_issue"
    feature_request = "feature_request"
    praise = "praise"
    churn_risk = "churn_risk"
    abuse_or_policy_violation = "abuse_or_policy_violation"
    account_access = "account_access"
    other = "other"


class Urgency(StrEnum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"

    @property
    def rank(self) -> int:
        return list(Urgency).index(self)


class Sentiment(StrEnum):
    negative = "negative"
    neutral = "neutral"
    positive = "positive"


class Confidence(StrEnum):
    low = "low"
    medium = "medium"
    high = "high"

    @property
    def rank(self) -> int:
        return list(Confidence).index(self)


class Channel(StrEnum):
    email = "email"
    web_form = "web_form"
    chat = "chat"
    app_review = "app_review"
    other = "other"


class Flag(StrEnum):
    ambiguous_classification = "ambiguous_classification"
    customer_not_found = "customer_not_found"
    anonymous_submission = "anonymous_submission"
    missing_context = "missing_context"
    tool_failure = "tool_failure"
    ungrounded_reference = "ungrounded_reference"
    possible_prompt_injection = "possible_prompt_injection"


class ReportStatus(StrEnum):
    pending_review = "pending_review"
    needs_manual_triage = "needs_manual_triage"
    approved = "approved"
    overridden = "overridden"
    rejected = "rejected"
    superseded = "superseded"  # the customer answered a question; a follow-up report replaces this one


# The id becomes a directory name, so it must never be able to express a path.
SUBMISSION_ID_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$"
# Identifiers are shown to the model as trusted metadata, so they must not be able to carry prose.
CUSTOMER_ID_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$"
EMAIL_PATTERN = r"^[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9-]{1,63}(\.[A-Za-z0-9-]{1,63}){1,8}$"
EMAIL_MAX_CHARS = 254


class Clarification(BaseModel):
    """A question an officer put to the customer after a triage, and what the customer replied."""

    question: str
    answer: str
    asked_by: str
    answered_at: datetime


class FeedbackSubmission(BaseModel):
    id: str = Field(pattern=SUBMISSION_ID_PATTERN)
    text: str
    customer_id: str | None = Field(default=None, pattern=CUSTOMER_ID_PATTERN)
    email: str | None = Field(default=None, pattern=EMAIL_PATTERN, max_length=EMAIL_MAX_CHARS)
    channel: Channel = Channel.web_form
    received_at: datetime
    follow_up_of: str | None = Field(default=None, pattern=SUBMISSION_ID_PATTERN)
    clarifications: list[Clarification] = Field(default_factory=list)


class Classification(BaseModel):
    """What the classification stage returns."""

    category: Category
    secondary_category: Category | None = None
    urgency: Urgency
    sentiment: Sentiment
    confidence: Confidence
    rationale: str
    clarifying_question: str | None = None


class ContextFact(BaseModel):
    fact: str
    source_id: str


class Reference(BaseModel):
    source_id: str
    used_for: str


class SuggestedAction(BaseModel):
    """A proposal for a human. Whether it needs approval is not the model's call: every one does."""

    action: str
    rationale: str
    source_ids: list[str] = Field(default_factory=list)
    agent_judgement: bool = False


class ReportDraft(BaseModel):
    """What the report stage returns, before code validates it."""

    summary: str
    category: Category
    urgency: Urgency
    urgency_change_reason: str | None = None
    customer_context: list[ContextFact] = Field(default_factory=list)
    references: list[Reference] = Field(default_factory=list)
    suggested_actions: list[SuggestedAction] = Field(default_factory=list)
    confidence: Confidence
    confidence_reason: str = ""
    open_questions: list[str] = Field(default_factory=list)


class ReviewDecision(BaseModel):
    decision: Literal["approved", "overridden", "rejected"]
    reviewer: str
    note: str | None = None
    replacement_action: str | None = None
    # What the officer says the report should have said. Exported later as a labelled test case.
    correct_category: Category | None = None
    correct_urgency: Urgency | None = None
    decided_at: datetime


class FeedbackReport(BaseModel):
    """The saved record a CS officer reviews."""

    submission: FeedbackSubmission
    status: ReportStatus
    classification: Classification | None = None
    summary: str
    category: Category | None = None
    urgency: Urgency | None = None
    urgency_change_reason: str | None = None
    customer_context: list[ContextFact] = Field(default_factory=list)
    references: list[Reference] = Field(default_factory=list)
    suggested_actions: list[SuggestedAction] = Field(default_factory=list)
    confidence: Confidence
    confidence_reasons: list[str] = Field(default_factory=list)
    flags: list[Flag] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    error: str | None = None
    reviews: list[ReviewDecision] = Field(default_factory=list)
    superseded_by: str | None = Field(default=None, pattern=SUBMISSION_ID_PATTERN)
