# Design write-up

Hugo, 1 January 2027

## Why this structure

**A fixed pipeline with one agentic stage.** Intake, classification, report
writing and validation always happen, in that order, so they are ordinary code.
Only context gathering is open-ended: which records matter depends on the
message, so that stage is a tool-calling loop in which the model chooses the
lookups and sees the results before choosing again.

Two alternatives lost. A fully fixed pipeline (always call every tool) is not
an agent and cannot follow up on what it finds. A free ReAct agent owning the
whole flow can skip the policy lookup or stop early, and is hard to test.

**Code checks what the model claims.** The model must cite a record id for every
fact, reference and action. Code strips any id that was not retrieved in this
run, and caps confidence whenever something went wrong (ambiguity, unknown
customer, failed tool, skipped source, suspected injection). The confidence a
reviewer sees is therefore not just the model's opinion of itself.

**One agent, no framework.** The loop is about ninety lines over the SDK. A
framework would hide exactly the part this exercise is about, and there is no
second role that needs its own agent.

**Classification is its own step**, so ambiguity is visible before any lookup
and steers which guideline is fetched. It costs one extra model call.

**Failure is a result, not a crash.** A failed stage produces a
`needs_manual_triage` report that keeps the customer's words, the
classification and the flags.

**People close two loops.** For an unsure report, the officer asks the
customer the report's question and records the reply; triage runs again on the
whole conversation. For a wrong one, the officer records the right category,
which becomes an eval case. Neither edits a prompt: a self-editing prompt can
be steered by any reviewer.

## What would change for production

- **Reliability:** runs become idempotent jobs on a queue keyed by submission
  id, with retries and a dead-letter path; the degraded report becomes a ticket
  in the real support system.
- **Cost and latency:** classify with a smaller model, cache the system prompts
  and tool definitions, and send backlogs through the batch API.
- **Evaluation:** a labelled set in the hundreds drawn from real tickets;
  officer corrections counted as labels once a second reviewer agrees; grounding
  rate, flag rate and override rate tracked per release.
- **Data:** real customer and policy retrieval (search over versioned policy
  documents), access control per tenant, and PII redaction in traces. The
  ToolBox already scopes lookups to the sender; production needs that enforced
  by the data service.
- **Safety:** the injection scan is a tripwire, not a defence. The real defence
  is structural (feedback is data, actions need approval, lookups are scoped)
  and should be tested with an adversarial set.

## What was left out, and why

- **Web UI, database, deployment:** they would show nothing about agent design.
- **Vector search:** nine policies; keyword matching is enough and is easier to
  inspect.
- **Batch roll-ups:** optional in the brief.
- **Acting on accounts:** the agent only recommends, deliberately.

Of the optional items, I built prompt-injection guardrails, an eval harness
(category, urgency, flags, required citations) and officer-mediated
clarification, because each bears on whether the report can be trusted.
