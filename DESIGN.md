# Design write-up

Hung Pham Quang, 2 January 2027

## Why this structure

**A fixed pipeline with one agentic stage.** Intake, classification, report
writing and validation always happen, in that order, so they are ordinary code.
Only context gathering is open-ended: which records matter depends on the
message, so that stage is a tool-calling loop in which the model chooses the
lookups and sees the results before choosing again. Classification runs first
as its own step, so ambiguity is visible before any lookup and steers which
guideline is fetched. That costs one more model call per message; in return
the category can be tested on its own.

Three alternatives lost. Always calling every tool is not an agent and cannot
follow up on what it finds. A free ReAct agent owning the whole flow can skip
the policy lookup or stop early, and is hard to test. Several agents would
only add hand-offs to debug: one message and three small sources fit in one
context, and no part of the work is independent enough to split. No framework
either: the loop is one short function, and a framework would hide it.

**Code checks what the model claims.** The model must cite a record id for every
fact and reference; an action with none is labelled the model's own judgement.
Code strips any id that was not retrieved in this run, and caps confidence
whenever something went wrong (ambiguity, unknown customer, failed tool,
skipped source, suspected injection). The confidence a reviewer sees is
therefore not just the model's opinion of itself.

**A person decides.** Every report waits for an officer to approve, override
or reject it; the `needs_manual_triage` report of a failed stage cannot be
approved. A customer's reply re-runs triage, and an officer's correction
becomes an eval case. Neither edits a prompt.

## What would change for production

- **Reliability:** runs become idempotent queue jobs with retries and a
  dead-letter path; the degraded report becomes a support ticket.
- **Cost and latency:** a smaller model to classify, prompt caching, the batch
  API for backlogs.
- **Evaluation:** hundreds of labelled real tickets; grounding, flag, override
  rates per release.
- **Data:** real customer and policy retrieval, per-tenant access control, PII
  redaction in traces; sender scoping enforced by the data service.
- **Safety:** the injection scan is only a tripwire. The structural defences
  (feedback is data, actions need approval, lookups are scoped) need an
  adversarial test set.

## What was left out, and why

No web UI, database or deployment: they would show nothing about agent design.
No vector search: with nine policies, keyword matching is enough and easier to
inspect. No batch roll-ups, which the brief makes optional. The agent never
acts on an account; it only recommends. Of the optional items I built injection
guardrails, an eval harness and officer-mediated clarification: each bears on
whether the report can be trusted.
