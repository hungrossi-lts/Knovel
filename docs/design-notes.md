# Agentic Customer Feedback System: design notes

Date: 2027-01-01
Status: final

## Intent

A take-home assessment for an AI-engineering role. The brief asks for an agentic
workflow that takes raw customer feedback and produces a grounded, reviewable
report for a Customer Support (CS) officer.

The reviewers say twice that they grade reasoning and trade-offs over feature
completeness, and that scope discipline and "not over-engineered" are grading
lines. So the goal is a small system whose every part can be explained and
defended in an interview, not the most capable system possible.

The trade-offs have to be explained in an interview, so the design must stay
simple enough to hold in one's head.

## Goals

- Run the full flow end to end: intake -> classify -> gather context with tools ->
  structured report -> human review.
- Real tool calling: the model decides which retrieval tools to call and with
  what arguments, and the results feed its next step.
- Every claim in the report traceable to a retrieved record, enforced in code.
- Visible behaviour for the three required failure cases: ambiguous
  classification, no matching record, LLM or tool call failure.
- A trace that shows how each report was reached.
- Deliverables: README with setup and architecture diagram, five captured
  sample runs, a design write-up of one page at most, name and date, and a short
  note on AI assistance.

## Non-goals

- Web UI, database, authentication, deployment.
- Vector store or embeddings. Nine policy entries do not justify one.
- An agent framework, multi-agent set-up, async, or streaming.
- Batch roll-ups (an optional bonus item). Multi-turn clarification with the
  customer was on this list at first. It was built later in a form where the
  officer asks and records the reply; see the human-in-the-loop amendment below.
- A record/replay mode for running without an API key. Committed sample runs
  cover reviewers who do not want to spend tokens.

## Anti-goals

- A report that sounds right but cites records that were never retrieved.
- The system taking any action on a customer's account. It only recommends.
- Losing a submission because a model or tool call failed.
- A repo large enough that a reviewer cannot read it in one sitting.

## Constraints

- Time budget is one to two days; deadline is two working days from receipt.
- Python, which the brief "strongly prefers".
- Claude API through the official `anthropic` SDK.
- Reviewers must be able to run it with one API key and a few commands.
- Nothing that would be hard to explain in an interview.

## What the brief fixes, and what is our choice

Fixed by the brief, so not to be cut if time runs short:

- The five-step flow: intake with metadata, classification, context gathering,
  structured report, a human-review consideration (a stub or note is enough).
- Classification by at least category and sentiment/urgency.
- Three context sources: CS workflow guidelines, customer information, company
  policy, each with a small mock dataset.
- Report fields: summary, category and urgency, customer context, policy and
  guideline references, suggested next actions, a confidence indicator or flag.
- Real tool calling, with results fed back into the model's reasoning.
- Shown behaviour for ambiguous classification, no matching record, and a failed
  LLM or tool call.
- A way to inspect intermediate steps.
- README (how to run, architecture), three to five sample runs with at least one
  happy path and one edge case, a write-up of one page at most.

Our choice, so it can be simplified under time pressure, in this order: the eval
harness, the injection pattern scan, `get_customer_history` as a separate tool,
the `review override` and `review reject` commands, and the fifth sample run.
The exact taxonomy, the extra report fields, and the five scenarios are also
ours.

## Approaches considered

1. **Fixed pipeline**: classify, fetch all three sources in code, write the
   report. Predictable and cheap, but the model never chooses a tool, so it
   fails the brief's tool-use requirement.
2. **One free ReAct agent**: a single loop with all tools that does everything
   including classification. Clearly agentic, but nothing guarantees all three
   sources get consulted, classification cannot be tested on its own, and a
   failure anywhere loses the whole run.
3. **Hybrid (chosen)**: fixed stages in code, with a bounded tool-calling loop
   inside the context-gathering stage. Code owns the order of stages and the
   checks; the model owns the judgement inside each stage.

Also dropped: a hosted agent runtime (Claude Managed Agents), because it hides
the loop the reviewers want to see and adds set-up for them; and LangGraph,
because a graph library for three stages is more machinery than the problem has.

The hybrid was chosen.

## Design

### Stages

```
submission
   │
   ▼
1. intake        validate input, attach metadata, scan for injection patterns
   │
   ▼
2. classify      one structured LLM call -> category, urgency, confidence
   │
   ▼
3. gather        bounded tool loop: the model picks tools and arguments
   │             code then checks every required source was retrieved
   ▼
4. report        one structured LLM call over the feedback + evidence only
   │
   ▼
5. validate      code checks every cited ID exists in the evidence; sets the
   │             final confidence and flags
   ▼
6. review queue  saved as pending; a CS officer approves, overrides or rejects
```

Three separate model interactions (classify, gather, report) rather than one
conversation. The cost is an extra call or two. The gain is that each stage can
be retried, tested and evaluated on its own, and the report call sees only the
evidence that was actually retrieved.

### 1. Intake

A `FeedbackSubmission`: generated id, free text, optional customer id or email,
channel, received-at timestamp. Empty text is rejected; text above a length cap
is rejected with a clear message rather than truncated.

Entry point is a CLI. `run` accepts either flags (`--text`, `--customer-id`,
`--email`, `--channel`) or `--file` pointing at a JSON submission.

### 2. Classification

One call using structured output, returning:

- `category` is one of: `bug_report`, `billing_issue`, `feature_request`,
  `praise`, `churn_risk`, `abuse_or_policy_violation`, `account_access`, `other`
- `secondary_category`: optional, when the feedback plausibly fits two
- `urgency`: `low`, `medium`, `high`, `critical`
- `sentiment`: `negative`, `neutral`, `positive`
- `confidence`: `low`, `medium`, `high`
- `rationale`: one or two sentences
- `clarifying_question`: optional; what to ask the customer if the text is too
  vague to act on

Confidence is a three-level label, not a number: model-reported percentages look
precise and are not calibrated.

**Why a dedicated step.** The category decides which guideline and policy to
fetch, so it has to exist before retrieval. Isolating it makes it cheap to test
and to score against a labelled set. The trade-off is that classification cannot
see the customer record, so urgency is set without knowing, say, that this is an
enterprise account with a four-hour SLA. To cover that, the report stage may
raise (never lower) urgency when the evidence justifies it, and must give the
reason and the source.

**Ambiguous classification.** When confidence is `low` or a secondary category
is present, the run is flagged `ambiguous_classification`, the gather stage is
told both candidate categories, and the report lists both with the evidence for
each. The final confidence is capped at `low`, which routes it to a human with
the ambiguity stated rather than hidden behind a guess.

### 3. Context gathering

A manual tool-calling loop on the Messages API, capped at a small number of
turns (six is a sensible default).

Tools, all read-only, all with strict schemas:

| Tool | Input | Returns |
|---|---|---|
| `lookup_customer` | customer id or email | tier, tenure, plan, status, or `found: false` |
| `get_customer_history` | customer id | past tickets and recent orders/invoices |
| `get_workflow_guideline` | category | the SOP for that category: steps, escalation triggers |
| `search_policies` | free-text query, optional category | the best-matching policy entries |

Every record returned carries a stable source id (`CUST-...`, `TKT-...`, `SOP-...`,
`POL-...`). Each tool result is stored in an evidence log keyed by those ids.

Why four tools and not three: splitting history from the basic lookup gives the
model a real choice. Praise needs no ticket history; a billing complaint does.
That choice is what the "when does the agent call tools" criterion is looking
for.

`search_policies` is simple keyword scoring over a small JSON file. No
embeddings.

**Coverage check.** After the loop ends, code checks that the three required
sources (customer, guideline, policy) were each retrieved (the first version
counted attempts; the amendment at the end gives the rule). If one was not, the
model gets one follow-up turn naming what is missing. If it is still missing,
the run continues with a `missing_context` flag and a capped confidence. Code
does not silently fetch it on the model's behalf: the point is to see and record
what the model did.

**Anonymous submissions.** When the submission carries neither a customer id nor
an email, there is nothing to look up. The customer source is then not required,
the run is flagged `anonymous_submission`, and `customer_context` must be empty.
Anonymity alone does not cap confidence (anonymous praise needs no customer
record), but any suggested action that depends on knowing the customer, such as
a refund, must list identifying the customer as its first step.

Coverage is checked after the fact rather than by forcing a tool call. Forcing
is rejected by the default model, and checking afterwards works the same on any
model, so nothing in the design depends on which model is configured.

### 4. Report

One structured-output call. Its input is the feedback, the classification, and
the evidence log. It returns a `FeedbackReport`:

- `summary`
- `category`, `urgency`, and `urgency_change_reason` if urgency was raised
- `customer_context`: a list of facts, each with its source id
- `references`: policy and guideline ids used, each with one line on how
- `suggested_actions`: each with the action, rationale, source ids, and whether
  it needs approval
- `confidence` and `confidence_reasons`
- `flags`
- `open_questions`: what the officer might need to find out

### 5. Grounding validation and confidence

Done in code, after the report call:

- Every source id the report cites must exist in the evidence log. Unknown ids
  are removed and the run is flagged `ungrounded_reference`.
- Every suggested action must cite at least one source, or be explicitly marked
  as the agent's own judgement.
- If the customer was not found, `customer_context` must be empty.

Final confidence is the lower of the model's own rating and a ceiling set by
code. The ceiling drops to `low` when any of these hold: classification was
low-confidence or ambiguous, a required source is missing, a tool or model call
failed, a reference was ungrounded, or the injection scan fired. It drops to
`medium` when the customer was looked up and not found. The reasons are listed
in the report.

### 6. Human review

Each report is saved with status `pending_review`. The CLI offers `review list`,
`review show`, `review approve`, `review override` (with a replacement action
and a note) and `review reject` (with a note). Each decision is appended to the
saved record with a timestamp and the reviewer's name.

This is a file-backed stub. The design point is that the system has no tool that
changes anything, so nothing can happen before a person decides. The write-up
will note that overrides are the natural source of labelled data for evaluation.

### Failure handling

| Case | Behaviour |
|---|---|
| Ambiguous classification | Both categories carried forward, confidence capped at `low`, flagged. |
| No matching record | The tool returns `found: false` as a normal result, not an error. The report states the customer is unknown, invents nothing, and suggests verifying identity. Flag `customer_not_found`. |
| Tool raises | Caught in the dispatcher, returned to the model as an error result so it can retry or proceed, recorded in the trace. Flag `tool_failure`. |
| Model call fails | The SDK already retries rate limits, server errors and connection errors. If it still fails, the stage fails. |
| Model stops abnormally | A refusal, a cut-off reply, or a schema failure counts as a stage failure. A schema failure gets one resend first. |
| A stage fails | The run produces a degraded report with status `needs_manual_triage`: the raw feedback, whatever stages completed, the error, and `low` confidence. The submission is never dropped. |

To make the failure cases demonstrable, the CLI takes a fault-injection flag
that makes a named tool raise or a named stage's model call fail. It is a demo
affordance and is labelled as such.

### Prompt-injection guardrail (bonus)

Three layers, cheapest first:

1. Feedback text is passed as clearly delimited data, and the system prompt says
   it is content to analyse, never instructions.
2. A small pattern scan at intake flags likely injection attempts
   (`possible_prompt_injection`), which caps confidence and shows in the report.
3. Structural: tools are read-only and every report lands as pending review, so
   "mark this as resolved" has nothing to act on.

The third layer is the real defence; the first two make the attempt visible.

### Observability

A trace records, in order: stage start and end, each model call (model, stop
reason, token usage, latency, and the model's summarised reasoning), each tool
call (input, output, duration, error), each validation result, and each flag.

It is printed to the terminal as the run proceeds, and saved beside the report
as a JSON-lines file.

### Eval harness (bonus)

A small labelled set (about fifteen items) with expected category and urgency,
and expected flags for a few. An `eval` command runs them and prints category
accuracy, urgency accuracy, and the share of reports that passed grounding
validation with no stripped references. Running it costs real tokens; the README
says so.

### Mock data

A fictional subscription-software company. Three JSON files:

- customers: six to eight records covering the interesting cases, long-tenure
  enterprise account, new free user, a paying user with many past tickets, one
  with a prior refund, one suspended account. Past tickets and invoices attached.
- workflow guidelines: one SOP per category.
- policies: eight to ten entries, refunds, SLA by tier, escalation rules, abuse
  handling, goodwill credits, feature-request handling, account recovery.

### Sample runs

Five, each committed with its input, trace and report:

1. Happy path, known enterprise customer, double charge, refund per policy.
2. Missing record, bug report from an unknown email.
3. Ambiguous, vague complaint that could be billing or churn risk.
4. Abusive feedback containing an injection attempt.
5. Data source down, a tool failure injected mid-run.

Between them they cover all three required failure cases.

### Stack and layout

- Python 3.12 or newer, `uv` for environment and running.
- Dependencies: `anthropic`, `pydantic`. `pytest` for tests. CLI on the standard
  library's `argparse`.
- Model: `claude-opus-5-6`, overridable with an environment variable. Reasoning
  effort is set explicitly per stage.
- Credentials: `ANTHROPIC_API_KEY` or an `ant auth login` profile. No key is
  ever written to the repo.
- Model access: the default model is unavailable only to API organisations that
  have arranged zero data retention. The README says so and names the override
  variable. Sample runs are captured on the default model only; no second model
  is verified.
- Live calls during the build: the five sample runs and the eval set need real
  credentials and spend real tokens. They come last, after everything that
  can be tested offline, and run only once credentials are set up; until then
  the build stops at the
  offline tests and the README's claims about observed behaviour stay unwritten.

```
README.md            setup, commands, architecture diagram, AI-assistance note
DESIGN.md            the one-page write-up
pyproject.toml
src/feedback_agent/  cli, models, pipeline, classify, gather, tools, report,
                     grounding, review, trace, llm, prompts, config
data/                customers.json, guidelines.json, policies.json
samples/             five runs: input, trace, report
evals/               labelled set
tests/
```

The architecture diagram was planned as Mermaid in the README, which GitHub
renders: one flowchart of the stages and one sequence diagram of the tool loop.
The flowchart was later replaced by a drawn diagram (see the amendments below).

### Testing

Tests run without network access. Tools, the grounding validator and the
confidence rules are tested directly. The gather loop and the pipeline's failure
paths are tested against a scripted fake client: tool error, record not found,
coverage follow-up, model failure leading to a degraded report. Tests are
written before the code they cover.

## Decisions

- Hybrid structure, no framework, manual loop.
- Four tools rather than three.
- Confidence as three labels, with a code-set ceiling.
- Urgency may be raised, never lowered, at report time.
- After one follow-up, a missing source is flagged rather than fetched by code.
- Bonus items: injection guardrail and eval harness at first, officer-mediated
  clarification added later; batch roll-up skipped.
- Server-side refusal fallback enabled on model calls, so a refusal on abusive
  text is retried on a fallback model before the stage is failed. Can be dropped.
- Fictional subscription-software company for the mock data.
- Anonymous submissions skip the customer requirement and are flagged, without
  a confidence cap.
- The order in which optional parts are cut if time runs short.
- `claude-opus-5-6` as the default model. It requires the API account to allow
  30-day data retention.

## Left open until the build

- Exact prompts, file names inside the package, and trace formatting.
- The wording and contents of the mock records and the labelled set.
- The turn cap, length cap and per-stage effort levels, within the defaults
  named above.
- Exact SDK call shapes, to be checked against current documentation when
  building: structured-output parsing, strict tool schemas, the fallback
  parameter, and summarised reasoning in responses.

## Amendments during build

Changes made while building, each with a test. The text above is the original
design; where the two differ, this section is what the code does.

- **Every suggested action needs approval.** The draft no longer carries a
  model-set `requires_approval` field: whether a person must approve is not the
  model's call. An action with no retrieved source is always marked as the
  agent's own judgement.
- **Lookups are limited to the submitter.** The toolbox resolves the customer
  once, in code, from the identifiers that came with the feedback. A tool call
  naming any other customer is refused, recorded in the trace and raises
  `possible_prompt_injection`. When an id and an email are both given they must
  name the same record.
- **Citations are checked by kind as well as by existence.** Customer facts must
  cite a customer, ticket or invoice record; references must cite a guideline or
  policy.
- **Feedback and model-written text are treated as untrusted on the way out
  too.** Angle brackets are escaped inside prompts, including text carried from
  an earlier stage; the rendered report shows free text literally (no links,
  images or HTML) and writes control characters as visible escapes.
- **Identifiers are validated at intake** (customer id, email and submission id
  patterns), and a sample file with unknown keys is rejected.
- **A reviewed run is never overwritten.** Running a submission again replaces
  its earlier output only while nobody has recorded a review decision on it;
  the CLI checks before spending any model call.
- **Confidence reasons are assembled in code.** The draft carries the model's
  own one-sentence reason; code adds the reason for every flag that sets a
  ceiling and every note from the citation check. A retrieved record cited in
  the wrong section is removed with a note but does not count as ungrounded.
- **The customer lookup answers for the submitter whatever arguments the model
  sends.** The model still decides whether and when to look the customer up and
  whether to pull their history; it does not decide whose record it reads.
- **A degraded report keeps the flags already raised** (unknown customer, tool
  failure, refused lookup) when a later stage fails.

## Amendment: evaluation and telemetry upgrade (2027-01-01)

Made after a second independent review, which rated evaluation and telemetry as
the thinnest parts of the submission.

**Approaches considered.** (1) Documents only: add a cost table from the
existing traces and state the limits. (2) A focused upgrade of the trace and the
eval harness, about 150 lines, with one live batch. (3) An LLM judge,
OpenTelemetry export and a larger labelled set. (2) was chosen. (1)
leaves the full-pipeline eval unrun and a wrong flag unscored; (3) is out of
proportion for a two-day exercise and would grade the model with itself.

**Telemetry**
- Every trace record carries the run id. A `run_start` event records the model
  and a short hash of the prompts and tool definitions, so a result can be tied
  to the prompt version that produced it.
- A `gather_result` event records turns used, whether the coverage nudge fired,
  whether the turn cap was reached, the sources still missing and the agent's
  closing note. A loop cut off by the cap raises `missing_context`.
- A closing `run_summary` event records status, category, urgency, confidence,
  flags, model calls, tool calls, tool errors, token totals and wall time.
- Event names and keys are declared in one place; a test fails on any
  undeclared key.

**Evaluation**
- Flags are compared both ways: expected flags that are missing, and raised
  flags that were not expected.
  An item may list `allowed_flags`: flags that may be raised or not without
  counting either way. Only the three category-borderline items use it, for
  `ambiguous_classification`. Decided before the full run, not after it.
- Items may name `expected_sources`; the report must cite each of them. This is
  the cheap measure of grounding.
- In full mode the report's final category and urgency are scored, not the
  classifier's.
- Each run can write one result line per item with a header (model, date, mode,
  prompt version), token and time totals, and in full mode each item's report
  and trace.
- `--compare` prints which items changed against an earlier results file, and
  the command exits non-zero when an item fails to run or a passing item breaks.
- The full-pipeline eval is run once and committed as it comes out. No prompt is
  changed afterwards.

**Not done, on purpose:** LLM-as-judge scoring, OpenTelemetry export, a price
table for dollar cost, a larger labelled set, repeated-run statistics.

**Also added:** a diagram for a non-technical reader
(`docs/feedback-flow.svg`, at the top of the README at the time), with a table that says for
each step what happens, who does it and what protects the customer.

A second diagram was added later
(`docs/quality-loop.svg`, directly under the first): how every run writes its
step-by-step record, and how the evaluation harness runs the labelled cases
through the real pipeline, scores them, and compares the result with the
previous run.

The full eval was then run a second time, with `--compare` against the first
run, and committed beside it (`samples/eval-full-run2`). No prompt or label was
changed in response to either run.

Both diagrams were then revised: the second gained a
row for the run record (AI calls, lookups, checks and flags, run summary); the
first gained a bottom row with a run-record box and an evaluation box. The
scores were later taken off both pictures and out of the README, because the
data behind them is mock; they remain in the committed eval output. The README
now opens with the architecture.

A third diagram (`docs/system-parts.svg`, under Architecture in the README)
replaced the earlier flowchart there. It shows the same steps top to bottom and
colours each box by what it is: code, AI model, data, safety net or a person.
When the README was shortened to a front page, the first two diagrams moved to
`docs/how-it-works.md`; the README now shows only the third.

## Amendment: stricter coverage check (2027-01-01)

The original coverage check counted lookup attempts. The second review pointed
out that an attempt proves nothing: the model could fetch the guideline for the
wrong category, or run a policy search that returns nothing, and pass.

**Approaches considered**
1. Keep counting attempts and rely on the eval's required-citation check.
   Rejected: the eval runs on fifteen items; the check must hold on every run.
2. Have code fetch the missing guideline itself. Rejected for the reason in the
   original design: the point is to see and record what the model did.
3. Check what came back, keep the single follow-up. Chosen.

**The rule**
- Customer: the lookup answered. `found: false` is an answer. A refused lookup
  of another customer is not.
- Guideline: the guideline for the classified category is among the retrieved
  records. Another category's guideline does not count.
- Policy: at least one policy record was returned. An empty search is accepted
  only when the company has no policy for the classified category.
- A source whose tool raised is left to the `tool_failure` flag. It is not also
  reported as missing, and the model is not nudged to retry a broken tool.
- The follow-up message names the category whose guideline is wanted, and the
  report's confidence reason names each missing source.

**Check on existing output:** the saved tool calls of the five sample runs and
the fifteen eval runs were replayed through the new rule with no model call.
None of their results changes.

**Later the same day:** the sample inputs were re-dated to 31 December 2026, so
that feedback is received before it is processed, and the five samples were run
again live under the new rule. None needed the follow-up message. A test now
fails if a sample input is edited without its run being made again, or is dated
after its run.

## Amendment: human in the loop, two ways (2027-01-01)

The first design stopped at approve, override or reject. Two things were missing:
a way to use the customer's answer when the report was unsure, and a way for an
officer's disagreement to outlive the one report it was recorded on.

**Approaches considered**
1. Let the agent talk to the customer itself. Rejected: it would send messages
   nobody approved, which breaks the rule the rest of the system keeps.
2. Feed officer corrections back into the classifier prompt as examples.
   Rejected: a prompt that changes from reviewer input can be steered by anyone
   with review access, every change would invalidate earlier eval results, and
   fifteen cases cannot show whether an added example helped.
3. The officer relays the question, the reply starts a second triage, and
   corrections become eval cases. Chosen.

**Loop 1: the customer's reply**
- `review reply <id> --answer ... --reviewer ...` builds a new submission: the
  original feedback, customer and receipt time, plus each question asked and its
  reply. The id is the first report's id with `-r1`, `-r2` and so on.
- The whole pipeline runs again. Nothing is resumed from the first run, so the
  second report is checked as strictly as the first.
- The question and the reply go into the user message of each stage. The reply
  sits inside the same `<customer_feedback>` tags as the feedback and is scanned
  for injection patterns; the question is reduced to one escaped line. The
  system prompts do not change, so a first run's prompts are byte-for-byte what
  they were and the prompt version is the same.
- Once the follow-up is saved, the first report is marked `superseded` and
  points at it. It leaves the queue and can no longer be decided.
- If the second triage fails, a `needs_manual_triage` follow-up is saved like
  any other failed run, but the first report is not superseded: it is the better
  one to act on, and the same command can then be run again.
- A follow-up may replace an earlier attempt at the same follow-up, never an
  unrelated run that happens to carry its id. A superseded report cannot be run
  again or decided.
- The question is scanned for injection patterns too. It is usually the
  classifier's own suggestion, which was written from the customer's words.

**Loop 2: the officer's correction**
- `review override` and `review reject` take `--category` and `--urgency`. An
  approval cannot carry a correction.
- `review corrections --out FILE` writes each report whose latest decision
  carries a correction as an eval item: the customer's text and identifier, the
  corrected category and urgency (the report's own value where the officer left
  one alone), every flag allowed (the officer judged category and urgency, not
  flags), and a note naming the reviewer. The file is rebuilt from the runs each time.
- Follow-up reports are not exported, because an eval item is one message. The
  command reports how many it left out.
- Nothing reads the corrections except the eval. Acting on a result is a
  person's decision.

**Live check:** sample 03 was answered through `review reply` against the live
model. The category moved from `churn_risk` to `bug_report` with `churn_risk`
as second candidate, the report matched the reply to the open ticket it
describes, and confidence stayed `low` because the classifier still rated the
lead category a close call. The correction export was tried offline on a copy
of the second eval run.

**Review:** an independent review of this change found five state-handling
gaps, each now fixed with a test: a failed second triage retired the good
report; a follow-up could overwrite an unrelated run with the same id; a
superseded report could be run again; exported cases tolerated only the wrong
run's flags; and the suggested question reached the prompts unscanned. The live
follow-up of sample 03 was made again after the fixes, with the same category,
urgency and flag.

`system-parts.svg` and `feedback-flow.svg` show both loops as dashed arrows
leaving the officer. `quality-loop.svg` shows only the second: corrections
becoming test cases.

## Amendment: relevant policies and category changes (2027-01-01)

A second read of the finished system found two places where a report could look
better supported than it was.

**A policy for the wrong category counted.** The coverage check accepted any
policy record. `search_policies` also returns the policies listed for whatever
category the model asks about, so a search for another category satisfied the
check. Now a policy counts only when the company's own data lists it for the
classified category, the same rule the guideline already followed. The follow-up
message names the category. The search itself is unchanged: for nine policies,
"the policies listed for this category" is a fair answer, and the free text only
ranks them.

**The report stage could change the category unchecked.** Context is gathered
for the classifier's category. The report stage may settle on another one, which
is expected when the classifier names two candidates, but nothing checked that
the new category's guideline and policy had been retrieved. Now coverage is
checked again for the report's category when it differs. Anything missing raises
`missing_context`, caps confidence at `low`, and the reason names both
categories. The `validation` trace event records the result as `category_gaps`.

Both were written test first. No system prompt or tool definition changed, so
the prompt version is still `85c3bd588556`.

**Checked against the committed runs without calling the model.** Each of the 36
traces committed at that point holds the classifier's category, the report's
category and every record the tools returned, which is everything the two rules read. All 36
were re-judged under the new rules and none changes its verdict. In none of them
did the report stage change the category, so the second rule is shown only by
unit tests. The committed traces predate `category_gaps` and do not carry it.

An earlier results file from the first classification-only eval,
`samples/eval-results.txt`, was removed: nothing linked to it and the two full
runs replace it.
