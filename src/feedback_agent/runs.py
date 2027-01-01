"""Where a run lives on disk: one folder per submission, holding the report and its trace."""

import re
from pathlib import Path

from feedback_agent.models import SUBMISSION_ID_PATTERN, FeedbackReport
from feedback_agent.trace import Trace, visible

REPORT_JSON = "report.json"
REPORT_MD = "report.md"
APPROVAL_NOTE = "Every action below is a proposal. Nothing is done until a human officer approves it."


class ReportNotFound(LookupError):
    def __init__(self, report_id: str) -> None:
        super().__init__(f"no report with id {report_id!r}")
        self.report_id = report_id


class RunExists(Exception):
    def __init__(self, report_id: str, directory: Path, why: str) -> None:
        super().__init__(
            f"the run for {report_id!r} in {directory} {why}, so it was left untouched; "
            "use another --runs-dir to run this submission again"
        )
        self.report_id = report_id


def _run_dir(runs_dir: Path, report_id: str) -> Path:
    """The folder for one report id. The id is checked so it can never name a path outside runs_dir."""
    if not re.fullmatch(SUBMISSION_ID_PATTERN, report_id):
        raise ValueError(f"invalid report id {report_id!r}")
    directory = runs_dir / report_id
    if directory.resolve().parent != runs_dir.resolve():
        raise ValueError(f"invalid report id {report_id!r}")
    return directory


def ensure_can_save(runs_dir: Path, report_id: str) -> None:
    """Raise RunExists if saving would destroy a record: a run someone reviewed, one a follow-up
    replaced, or one that cannot be read.

    A run nobody has reviewed may be run again; its earlier output is replaced.
    """
    directory = _run_dir(runs_dir, report_id)
    if not directory.exists():
        return
    try:
        existing = load_report(runs_dir, report_id)
    except (ReportNotFound, ValueError, OSError):
        raise RunExists(report_id, directory, "could not be read") from None
    if existing.reviews:
        raise RunExists(report_id, directory, "already has a review decision")
    if existing.superseded_by:
        raise RunExists(report_id, directory, f"was replaced by its follow-up {existing.superseded_by}")


def _write_report(directory: Path, report: FeedbackReport) -> None:
    (directory / REPORT_JSON).write_text(report.model_dump_json(indent=2) + "\n", encoding="utf-8")
    (directory / REPORT_MD).write_text(render_markdown(report), encoding="utf-8")


def save_run(report: FeedbackReport, trace: Trace, runs_dir: Path) -> Path:
    ensure_can_save(runs_dir, report.submission.id)
    directory = _run_dir(runs_dir, report.submission.id)
    directory.mkdir(parents=True, exist_ok=True)
    _write_report(directory, report)
    trace.save(directory)
    return directory


def save_report(report: FeedbackReport, runs_dir: Path) -> None:
    """Rewrite the report of an existing run, for example after a review. The trace is not touched."""
    directory = _run_dir(runs_dir, report.submission.id)
    if not (directory / REPORT_JSON).is_file():
        raise ReportNotFound(report.submission.id)
    _write_report(directory, report)


def load_report(runs_dir: Path, report_id: str) -> FeedbackReport:
    try:
        path = _run_dir(runs_dir, report_id) / REPORT_JSON
    except ValueError:
        raise ReportNotFound(report_id) from None
    if not path.is_file():
        raise ReportNotFound(report_id)
    try:
        return FeedbackReport.model_validate_json(path.read_text(encoding="utf-8"))
    except ValueError as err:
        raise ValueError(f"{path} is not a valid report: {err}") from err


def list_reports(runs_dir: Path) -> list[FeedbackReport]:
    if not runs_dir.is_dir():
        return []
    ids = [child.name for child in runs_dir.iterdir() if (child / REPORT_JSON).is_file()]
    reports = [load_report(runs_dir, report_id) for report_id in ids]
    return sorted(reports, key=lambda report: (report.submission.received_at, report.submission.id))


# Free text is shown as literal text: no links, images or HTML. Only the characters that could
# build those are escaped, so ordinary prose (billing_issue, 2*3, Alder & Pine) stays readable.
_MARKDOWN_ESCAPES = str.maketrans({"\\": "\\\\", "[": "\\[", "]": "\\]", "<": "&lt;", ">": "&gt;"})


# An "&" that starts a character reference (&#x202E; &#91; &lt;) would be decoded by a markdown
# renderer into the very character this module escapes, so only those ampersands are escaped.
_CHARACTER_REFERENCE = re.compile(r"&(?=#\d+;|#[xX][0-9a-fA-F]+;|[A-Za-z][A-Za-z0-9]*;)")


def _inline(text: str) -> str:
    """Free text on one line, rendered literally. Bare URLs are broken so they do not autolink."""
    line = _CHARACTER_REFERENCE.sub("&amp;", " ".join(text.split())).translate(_MARKDOWN_ESCAPES)
    line = line.replace("://", ":\\/\\/").replace("www.", "www\\.")
    return "\\" + line if line.startswith("#") else line


def _code(value: object) -> str:
    """A value for a code span, where backslash escapes do not apply: it must not hold a backtick."""
    return "`" + " ".join(str(value).split()).replace("`", "'") + "`"


def _ids(source_ids: list[str]) -> str:
    return ", ".join(_code(source_id) for source_id in source_ids)


def _fenced(text: str) -> list[str]:
    """Verbatim text in a code fence longer than any run of backticks inside it."""
    longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
    fence = "`" * max(3, longest + 1)
    return [f"{fence}text", text, fence]


def _section(title: str, lines: list[str]) -> list[str]:
    return [f"## {title}", "", *(lines or ["None."]), ""]


def _classification_lines(report: FeedbackReport) -> list[str]:
    found = report.classification
    if found is None:
        return []
    lead = report.category or found.category
    category = f"- Category: {_code(lead)}"
    if lead is not found.category:
        category += f" (chosen by the report stage; the classifier led with {_code(found.category)})"
    elif found.secondary_category:
        category += f" (second candidate: {_code(found.secondary_category)})"
    urgency = f"- Urgency: {_code(report.urgency or found.urgency)}"
    if report.urgency_change_reason:
        urgency += (
            f" (classifier said {_code(found.urgency)}; raised: {_inline(report.urgency_change_reason)})"
        )
    return [
        category,
        urgency,
        f"- Sentiment: {_code(found.sentiment)}",
        f"- Classifier confidence: {_code(found.confidence)}",
        f"- Rationale: {_inline(found.rationale)}",
    ]


def _action_lines(report: FeedbackReport) -> list[str]:
    if not report.suggested_actions:
        return []
    lines = [APPROVAL_NOTE, ""]
    for number, action in enumerate(report.suggested_actions, start=1):
        sources = _ids(action.source_ids) if action.source_ids else "none (agent judgement)"
        lines.append(f"{number}. **{_inline(action.action)}** {_inline(action.rationale)} Sources: {sources}")
    return lines


def _review_lines(report: FeedbackReport) -> list[str]:
    lines = []
    for review in report.reviews:
        line = f"- {review.decided_at.isoformat()}: **{review.decision}** by {_inline(review.reviewer)}"
        if review.replacement_action:
            line += f". Replacement action: {_inline(review.replacement_action)}"
        if review.correct_category:
            line += f". Correct category: {_code(review.correct_category)}"
        if review.correct_urgency:
            line += f". Correct urgency: {_code(review.correct_urgency)}"
        if review.note:
            line += f". Note: {_inline(review.note)}"
        lines.append(line)
    return lines


def _conversation_lines(report: FeedbackReport) -> list[str]:
    lines: list[str] = []
    for asked in report.submission.clarifications:
        lines += [
            f"**Asked by {_inline(asked.asked_by)}:** {_inline(asked.question)}",
            "",
            f"Customer's reply, recorded {asked.answered_at.isoformat()}:",
            "",
            *_fenced(asked.answer),
            "",
        ]
    return lines[:-1]


def render_markdown(report: FeedbackReport) -> str:
    submission = report.submission
    who = ", ".join(_code(value) for value in (submission.customer_id, submission.email) if value)
    header = [
        f"# Feedback report {submission.id}",
        "",
        f"- Status: {_code(report.status)}",
        f"- Received: {submission.received_at.isoformat()} via {_code(submission.channel)}",
        f"- Customer identifier: {who or 'none supplied'}",
    ]
    if submission.follow_up_of:
        header.append(f"- Follow-up of: {_code(submission.follow_up_of)}")
    if report.superseded_by:
        header.append(f"- Superseded by: {_code(report.superseded_by)}")
    if report.error:
        header.append(f"- Error: {_inline(report.error)}")
    reasons = [f"- {_inline(reason)}" for reason in report.confidence_reasons]
    confidence = [f"**{report.confidence}**", *([""] if reasons else []), *reasons]
    facts = [f"- {_inline(fact.fact)} ({_code(fact.source_id)})" for fact in report.customer_context]
    references = [f"- {_code(ref.source_id)}: {_inline(ref.used_for)}" for ref in report.references]
    sections = [
        _section("Feedback", _fenced(submission.text)),
        *(
            [_section("Conversation with the customer", _conversation_lines(report))]
            if submission.clarifications
            else []
        ),
        _section("Classification", _classification_lines(report)),
        _section("Summary", [_inline(report.summary)] if report.summary.strip() else []),
        _section("Customer context", facts),
        _section("References", references),
        _section("Suggested actions", _action_lines(report)),
        _section("Confidence", confidence),
        _section("Flags", [f"- {_code(flag)}" for flag in report.flags]),
        _section("Open questions", [f"- {_inline(question)}" for question in report.open_questions]),
        _section("Review history", _review_lines(report)),
    ]
    lines = [*header, ""]
    for section in sections:
        lines.extend(section)
    # Feedback is shown verbatim, so every line is made safe to print or `cat` on the way out.
    safe = [visible(line) for line in "\n".join(lines).rstrip().split("\n")]
    return "\n".join(safe) + "\n"
