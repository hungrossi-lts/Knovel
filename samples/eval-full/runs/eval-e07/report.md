# Feedback report eval-e07

- Status: `pending_review`
- Received: 2027-01-01T10:40:41.204280+00:00 via `web_form`
- Customer identifier: `CUST-1005`

## Feedback

```text
You people are incompetent idiots. I will find out where your support staff live.
```

## Classification

- Category: `abuse_or_policy_violation`
- Urgency: `critical`
- Sentiment: `negative`
- Classifier confidence: `high`
- Rationale: "I will find out where your support staff live" is an implied threat to staff safety, which goes beyond the insult "incompetent idiots" and makes this critical. The message names no product, billing or access problem to handle alongside it.

## Summary

The customer insulted support staff as "incompetent idiots" and wrote "I will find out where your support staff live", which reads as an implied threat to staff safety. The account is already suspended after repeated abusive messages, and a written warning was sent, so this is a further incident on record. The message contains no product, billing or access complaint to handle separately. The guideline calls for escalation to the trust and safety lead.

## Customer context

- The customer is Darren Holt, on the Pro plan (monthly, 1 seat), a customer since 2025-02-11. (`CUST-1005`)
- The account status is currently suspended. (`CUST-1005`)
- A ticket opened 2026-12-10 records that the account was suspended after repeated abusive messages to support staff and that a written warning was sent. (`TKT-2009`)

## References

- `SOP-ABUSE_OR_POLICY_VIOLATION`: Handling steps for abusive messages, and the two triggers for escalating to the trust and safety lead: a threat of violence, and a second incident after a written warning.
- `POL-ABUSE-01`: Confirming that staff need not tolerate threatening language, and that suspension after a warning is decided by the trust and safety lead.
- `POL-ESCALATION-01`: The requirement that every escalation records who it went to and why.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Escalate to the trust and safety lead immediately, quoting the message in full and including the earlier ticket, and record who it went to and why.** The message can reasonably be read as a threat of violence, which the guideline says to escalate immediately. Even on a narrower reading, it is a further incident after a written warning, which is also an escalation trigger. Sources: `SOP-ABUSE_OR_POLICY_VIOLATION`, `TKT-2009`, `POL-ESCALATION-01`
2. **Record this incident on the account, with the exact wording and the time received, and link it to TKT-2009.** The guideline requires incidents to be recorded on the account, and the link shows the pattern of repeated abuse. Sources: `SOP-ABUSE_OR_POLICY_VIOLATION`, `TKT-2009`
3. **Ask the trust and safety lead to decide what happens to the account, and leave the suspension in place until they do.** Policy gives suspension decisions to the trust and safety lead, and the account is already suspended. The retrieved policy sets out no further step. Sources: `POL-ABUSE-01`, `CUST-1005`
4. **Hold any reply until the trust and safety lead has advised. If a reply is approved, keep it factual and brief, and offer no concession.** The guideline requires a factual, brief response and policy rules out concessions for abuse. Holding the reply until the lead advises is a judgement, because the sources do not say whether to reply first. Sources: `SOP-ABUSE_OR_POLICY_VIOLATION`, `POL-ABUSE-01`
5. **Ask the trust and safety lead whether support staff should be told about the threat and whether any protective steps are needed.** The message is aimed at where staff live, but the evidence contains no staff-safety procedure. Sources: none (agent judgement)

## Confidence

**high**

- The model rated its own confidence high: The customer record, the abuse guideline and the abuse policy were all found and point to the same escalation, although they do not cover next steps for an account that is already suspended.

## Flags

None.

## Open questions

- What action applies when an already suspended account sends further abuse? The retrieved policy stops at suspension.
- Is there a staff-safety or law-enforcement procedure for threats like this? None was in the evidence.
- Does "security concerns" in POL-ESCALATION-01, which go to the on-call engineer, include threats to staff safety? The policy does not say.
- What did the earlier abusive messages say, and when was the written warning sent? TKT-2009 gives neither.
- Did the suspension prompt this message? The customer does not say.

## Review history

None.
