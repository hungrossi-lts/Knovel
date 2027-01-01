# Feedback report eval-e03

- Status: `pending_review`
- Received: 2027-01-01T10:39:15.791485+00:00 via `web_form`
- Customer identifier: `CUST-1001`

## Feedback

```text
Since this morning every project opens as a blank page for all 120 of our users. We cannot work at all.
```

## Classification

- Category: `bug_report`
- Urgency: `critical`
- Sentiment: `negative`
- Classifier confidence: `high`
- Rationale: The customer reports that "every project opens as a blank page for all 120 of our users" since this morning, which is a product malfunction. "We cannot work at all" meets the critical threshold.

## Summary

Meridian Logistics, an enterprise customer with 120 seats, reports that since this morning every project opens as a blank page for all 120 of its users and that they cannot work at all. This meets the critical threshold for an enterprise customer blocked from working, and the first response is due within 4 hours of receipt, by about 14:39 UTC on 2027-01-01. The outage rests on the customer's account only: system status was not checked, and the cause and the state of their project data are unknown. Separately, the account shows two paid invoices for December 2026 that may be a duplicate charge, which the customer did not mention.

## Customer context

- Meridian Logistics is an active enterprise-tier customer on the Enterprise monthly plan with 120 seats, so the 120 affected users reported match the full seat count. (`CUST-1001`)
- Customer since 2021-03-15. (`CUST-1001`)
- An earlier bug report from August 2026, about CSV export dropping the last column, is resolved and does not appear related. (`TKT-2001`)
- A November 2026 request for SSO group mapping is closed and does not appear related. (`TKT-2002`)
- Invoice dated 2026-12-01 for 2,400 USD, described as "Enterprise plan, December 2026", is marked paid. (`INV-3001`)
- A second invoice with the same date, amount and description is also marked paid, which may be a duplicate charge. (`INV-3002`)

## References

- `SOP-BUG_REPORT`: Steps for handling the bug report, and the trigger to treat a blocked enterprise customer as critical.
- `POL-SLA-01`: The 4-hour, around-the-clock first response time for enterprise, and confirmation of critical urgency.
- `POL-ESCALATION-01`: Sending outages to the on-call engineer and recording who the escalation went to and why.
- `POL-GOODWILL-01`: Conditions and limit for a possible goodwill credit once fault is established.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Escalate to the on-call engineer as a suspected outage, recording who it went to and why. Ask them to check whether other customers are affected and whether Meridian's project data is intact.** Policy sends outages to the on-call engineer, and all 120 users are reported as blocked. Blank pages alone do not show whether data is safe. Sources: `POL-ESCALATION-01`, `SOP-BUG_REPORT`, `CUST-1001`
2. **Log the bug with engineering, including the enterprise tier, the 120 affected users and the symptom as reported, and add reproduction details as they arrive.** The guideline requires a logged bug with plan tier and any reproduction steps. The retrieved history shows no open ticket for this problem. Sources: `SOP-BUG_REPORT`, `CUST-1001`
3. **Reply to the customer before about 14:39 UTC on 2027-01-01 with the ticket reference and the 4-hour enterprise response time. Ask for the exact start time, browser details, any error messages and whether anything changed on their side.** Enterprise first response is due within 4 hours around the clock, and the feedback lacks the details engineering would need to reproduce the problem. Sources: `POL-SLA-01`, `SOP-BUG_REPORT`
4. **Once the cause is known, consider a goodwill credit of up to one month of the plan fee, after checking that none was given in the past six months.** A credit is allowed only when the company was at fault and the customer was materially inconvenienced. Fault is not yet established. Sources: `POL-GOODWILL-01`
5. **Separately from the outage, ask billing to check whether INV-3001 and INV-3002 are a duplicate charge for December 2026.** Both invoices have the same date, amount and description and are marked paid. This should not delay the outage response. Sources: `INV-3001`, `INV-3002`

## Confidence

**high**

- The model rated its own confidence high: The customer record, bug guideline and response-time policy were all found and agree on critical handling, although the outage itself is not yet independently confirmed.

## Flags

None.

## Open questions

- Is there a confirmed outage, and are other customers affected? System status could not be checked.
- Is the customer's project data intact, or is this only a display problem?
- When exactly did the problem start, and which browsers and error messages are involved?
- Did anything change on the customer's side before the problem began?
- Are INV-3001 and INV-3002 a genuine duplicate charge, or is there a valid reason for both?

## Review history

None.
