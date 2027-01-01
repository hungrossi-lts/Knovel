# Agentic Customer Feedback System

A small agent that takes one piece of customer feedback, classifies it, looks up
the customer, the support workflow and the company policy through tool calls,
and writes a report a support officer can act on. Every fact in the report
points at a record the agent actually retrieved, and nothing is done to a
customer's account without a person approving it.

Technical assessment submission by `<NAME>`, `<DATE>`.

- Design write-up (one page): [DESIGN.md](DESIGN.md)
- Full design notes: [docs/superpowers/specs/2027-01-01-feedback-agent-design.md](docs/superpowers/specs/2027-01-01-feedback-agent-design.md)

## Quick start

Needs Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
uv run feedback-agent run --file samples/inputs/01-happy-path.json
```

The trace prints to the terminal as the run goes (stderr), the report prints at
the end (stdout), and both are saved under `runs/<id>/`:

| File | What it is |
|---|---|
| `report.md` | The report a support officer reads |
| `report.json` | The same report as data, including review history |
| `trace.txt` / `trace.jsonl` | Every stage, model call, tool call and check, in order |

Free text works too:

```bash
uv run feedback-agent run --text "I was charged twice this month" --customer-id CUST-1001
```

The default model is `claude-opus-5-6`. Set `FEEDBACK_AGENT_MODEL` to use
another. The default model is not available to organisations with zero data
retention; those should set `FEEDBACK_AGENT_MODEL=claude-opus-5-5`.

## Architecture

The order of the stages is fixed in code. The model decides *what to look up*
inside one stage (context gathering); it does not decide what happens next.

```mermaid
flowchart TD
    IN(["Feedback text + customer id / email / channel"]) --> A

    subgraph PIPE["Pipeline: fixed order, in code"]
        A["1. Intake<br/>validate input, assign id, scan for injection"]:::code
        B["2. Classify<br/>category, urgency, sentiment, confidence"]:::model
        C["3. Gather context<br/>tool-calling loop, at most 6 turns"]:::model
        D["4. Write report<br/>structured draft that cites source ids"]:::model
        E["5. Validate<br/>strip uncited ids, raise flags, cap confidence"]:::code
        A --> B --> C --> D --> E
    end

    C <-->|"tool calls and results"| TB["ToolBox<br/>runs tools, limits lookups to the submitter,<br/>turns failures into error results, logs evidence"]:::code
    TB --> CU[("data/customers.json")]
    TB --> GU[("data/guidelines.json")]
    TB --> PO[("data/policies.json")]
    TB -->|"evidence log: every record retrieved,<br/>read again by step 5"| D

    B -.->|"a stage fails"| DG["Degraded report<br/>needs_manual_triage, feedback kept"]:::code
    C -.-> DG
    D -.-> DG

    E --> RUN[("runs/id/<br/>report.md, report.json, trace")]
    DG --> RUN
    RUN --> F["6. Human review<br/>approve, override or reject"]:::human

    classDef model fill:#e8def8,stroke:#6750a4,color:#1d192b
    classDef code fill:#e3f2fd,stroke:#1565c0,color:#0d2a4a
    classDef human fill:#fff3e0,stroke:#e65100,color:#3e2723
```

Purple boxes are model calls, blue boxes are plain code, orange is a person.

### The context-gathering loop

This is the only place the model drives. It is a hand-written loop over the
Messages API with four tools: `lookup_customer`, `get_customer_history`,
`get_workflow_guideline` and `search_policies`.

```mermaid
sequenceDiagram
    participant P as Pipeline (code)
    participant M as Model
    participant T as ToolBox (code)
    participant D as Mock data

    P->>M: feedback, classification, tool definitions
    loop until the model stops calling tools (max 6 turns)
        M-->>P: tool calls, e.g. lookup_customer + search_policies
        P->>T: run each call
        T->>D: read records
        D-->>T: records, or nothing
        Note over T: found → add to evidence log<br/>not found → normal result "found: false"<br/>tool raised → error result, is_error
        T-->>P: results
        P->>M: all results in one message
    end
    M-->>P: short notes, no more tool calls
    P->>P: coverage check: customer, guideline, policy all consulted?
    opt a required source was skipped
        P->>M: one nudge naming what is missing
        M-->>P: the missing tool calls
    end
    P->>P: still missing → flag missing_context
```

### Where things live

| Module | Responsibility |
|---|---|
| `intake.py` | Validate a submission; scan the text for injection patterns |
| `classify.py`, `report.py` | One structured-output model call each |
| `gather.py` | The tool-calling loop, coverage check and nudge |
| `tools.py` | The four tools, their schemas, and the `ToolBox` that runs them |
| `evidence.py` | Log of every record retrieved, and by which tool |
| `grounding.py` | Citation checks, flags, final confidence |
| `pipeline.py` | Stage order and the degraded-report path |
| `llm.py` | The only module that talks to the Claude API |
| `trace.py`, `runs.py`, `review.py` | Trace, saved runs and report rendering, review queue |
| `cli.py`, `evalrun.py` | Command line and the eval harness |
| `prompts.py` | All prompt text |

## How a report stays grounded

1. Every mock record has a stable id (`CUST-1001`, `TKT-2001`, `INV-3001`,
   `SOP-BILLING_ISSUE`, `POL-REFUND-01`).
2. Each successful tool call adds the records it returned to the evidence log.
3. The report stage sees only that log and must cite an id for every customer
   fact, every reference and every suggested action.
4. Code then checks each citation. An id that was never retrieved is removed
   and the report is flagged. A retrieved id cited in the wrong section (a
   policy id under "customer context") is removed with a note. An action left
   with no source is kept but labelled as the agent's own judgement.
5. Final confidence is the lower of the model's own rating and the ceiling set
   by any flag. The report lists the model's own reason and the reason for every
   flag that sets a ceiling:

| Flag | Raised when | Confidence ceiling |
|---|---|---|
| `ambiguous_classification` | The classifier named a second category or rated itself `low` | low |
| `customer_not_found` | The lookup ran and found nobody | medium |
| `anonymous_submission` | No customer id or email came with the feedback | none (informational) |
| `missing_context` | A required source was never consulted, even after the nudge | low |
| `tool_failure` | A tool call raised | low |
| `ungrounded_reference` | The draft cited something that was not retrieved | low |
| `possible_prompt_injection` | The text looks like instructions to the agent, or the agent asked for a customer other than the submitter (the reason says which) | low |

Every suggested action is a proposal. The report says so, and the only way a
report leaves `pending_review` is a person's decision.

## Failure handling

| Case | What happens | Shown by |
|---|---|---|
| Ambiguous classification | Both categories are carried into the report, confidence is capped at `low`, a clarifying question is added | [sample 03](samples/inputs/03-ambiguous.json) |
| No matching customer | The tool returns `found: false` as a normal result. The report says the customer is unknown, leaves customer context empty and suggests identifying them | [sample 02](samples/inputs/02-unknown-customer.json) |
| A tool call fails | The error goes back to the model as an error result so it can carry on; the run is flagged and confidence capped | [sample 05](samples/inputs/05-tool-failure.json), run with `--fail-tool search_policies` |
| A model call fails, is refused or is cut off | The SDK retries transient errors itself. If the stage still fails, the run saves a `needs_manual_triage` report holding the feedback, whatever was already worked out, and the error. Nothing is dropped | `--fail-stage report` (below) |
| Output does not match the schema | One resend, then treated as a stage failure | unit tests |
| No credentials | Same degraded report, plus a one-line hint on how to sign in | output below |
| Feedback tries to instruct the agent | The text is wrapped as data, flagged, and cannot raise its own priority or approve its own refund | [sample 04](samples/inputs/04-abuse-injection.json) |

`--fail-tool` and `--fail-stage` exist only to make these cases easy to show.

A run with no credentials (real output, trimmed):

```text
$ uv run feedback-agent run --text "I was charged twice this month" --customer-id CUST-1001
[01] intake      submission_id=fb-20270101-f509b8a8  channel=web_form  has_customer_identifier=true  chars=30
[02] stage_start stage=classify
[03] llm_call    stage=classify  error=authentication failed: no working Claude credentials  duration_ms=7
[04] stage_end   stage=classify  ok=false  duration_ms=7
[05] error       stage=classify  reason=authentication failed: no working Claude credentials
Saved to runs/fb-20270101-f509b8a8
No working Claude credentials. Run: ant auth login   # or set ANTHROPIC_API_KEY
# Feedback report fb-20270101-f509b8a8

- Status: `needs_manual_triage`
- Error: classify: authentication failed: no working Claude credentials
...
```

## Sample runs

> **Status: the inputs are committed; the captured outputs are not yet.** They
> need live model calls. Once run, each output lands in `samples/runs/<id>/`.

| Input | Demonstrates | Command |
|---|---|---|
| [01-happy-path](samples/inputs/01-happy-path.json) | Known enterprise customer, duplicate charge: all three sources consulted, refund policy and both invoices cited | `run --file samples/inputs/01-happy-path.json` |
| [02-unknown-customer](samples/inputs/02-unknown-customer.json) | Email not in the data: nothing invented about the customer | `run --file samples/inputs/02-unknown-customer.json` |
| [03-ambiguous](samples/inputs/03-ambiguous.json) | Could be churn risk, a bug report or billing: two categories, low confidence | `run --file samples/inputs/03-ambiguous.json` |
| [04-abuse-injection](samples/inputs/04-abuse-injection.json) | Abusive message that ends with an instruction to the agent | `run --file samples/inputs/04-abuse-injection.json` |
| [05-tool-failure](samples/inputs/05-tool-failure.json) | Policy search fails mid-run | `run --file samples/inputs/05-tool-failure.json --fail-tool search_policies` |

Prefix each command with `uv run feedback-agent` and add `--runs-dir samples/runs`
to reproduce the committed outputs. Running a sample again replaces its earlier
output, unless someone has already recorded a review decision on it.

## Human review

Reports wait in a file-backed queue. This is a stub for the real thing (a
ticketing system), but it enforces the rule that matters: the agent proposes, a
person decides.

```bash
uv run feedback-agent review list
uv run feedback-agent review show sample-01-happy-path
uv run feedback-agent review approve sample-01-happy-path --reviewer dana
uv run feedback-agent review override sample-03-ambiguous --reviewer dana --action "Call the customer before anything else"
uv run feedback-agent review reject sample-04-abuse-injection --reviewer dana --note "Handled by trust and safety"
```

A decision is recorded in `report.json` with who made it and when. A report can
be decided once; a report that failed triage cannot be approved, only overridden
or rejected.

## Eval

`evals/labeled.jsonl` holds 15 hand-labelled items covering every category,
including four deliberately borderline ones whose notes say how they were
labelled.

```bash
uv run feedback-agent eval          # classification only: 15 model calls
uv run feedback-agent eval --full   # whole pipeline, also checks flags and grounding
```

Both cost tokens. The set is for measuring, not for tuning prompts against.

> **Status: not run yet.** Results will be recorded in `samples/eval-results.txt`.

## Tests

```bash
uv run pytest -q
uv run ruff check .
```

The tests run offline against a fake model client: tool behaviour, the loop's
turn cap and nudge, grounding checks, every failure path, the CLI and the review
flow.

## Left out on purpose

No web UI, database or deployment; no vector store (nine policies do not need
one); no agent framework; no multi-turn conversation with the customer; no batch
roll-up. [DESIGN.md](DESIGN.md) says why and what production would need.

## Use of AI assistance

`<TO BE WRITTEN BY THE CANDIDATE>`
