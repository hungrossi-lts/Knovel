# Feedback report eval-e03

- Status: `pending_review`
- Received: 2027-01-01T13:39:43.692715+00:00 via `web_form`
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
- Rationale: The customer reports that "every project opens as a blank page for all 120 of our users" since this morning, which is a product malfunction, and "We cannot work at all" meets the critical threshold.

## Summary

Meridian Logistics, an enterprise customer, reports that since this morning every project opens as a blank page for all 120 of its users and that they cannot work at all. The 120 users match the account's seat count, so the whole account appears to be affected. No earlier ticket in the retrieved history describes this problem, and the cause is not known. Enterprise first response is due within 4 hours of receipt, which is about 17:39 UTC on 2027-01-01.

## Customer context

- Meridian Logistics is an active enterprise-tier customer on the Enterprise (monthly, 120 seats) plan, and has been a customer since 2021-03-15. (`CUST-1001`)
- An earlier bug report from 2026-08-12, about CSV export dropping the last column, is resolved and does not describe blank pages. (`TKT-2001`)
- A feature request from 2026-11-03 for SSO group mapping is closed and is not about this problem. (`TKT-2002`)
- Invoice dated 2026-12-01 for 2,400 USD, described as "Enterprise plan, December 2026", is paid. (`INV-3001`)
- A second invoice with the same date, amount and description as INV-3001 is also paid, which may be a duplicate charge; the customer did not mention it. (`INV-3002`)

## References

- `SOP-BUG_REPORT`: Steps for handling the bug report, and the trigger to treat a blocked enterprise customer as critical.
- `POL-SLA-01`: The 4-hour, around-the-clock enterprise first response time and confirmation of critical treatment.
- `POL-ESCALATION-01`: Sending outages to the on-call engineer and recording who the escalation went to and why.
- `POL-GOODWILL-01`: Conditions for a possible goodwill credit once fault is established.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Escalate to the on-call engineer as a suspected outage affecting the whole account, and record who it went to and why.** The customer reports that all 120 users are blocked, and outages go to the on-call engineer. Sources: `POL-ESCALATION-01`, `SOP-BUG_REPORT`, `CUST-1001`
2. **Log the bug with engineering as critical, including the Enterprise tier, the 120 affected users, the "since this morning" start and the blank-page symptom.** The guideline requires logging with plan tier and any reproduction steps, and no retrieved ticket covers this problem. Sources: `SOP-BUG_REPORT`, `CUST-1001`, `TKT-2001`, `TKT-2002`
3. **Reply to the customer before about 17:39 UTC on 2027-01-01 with the ticket reference and the 4-hour enterprise response time, acknowledging that their team is blocked.** Enterprise first response is due within 4 hours around the clock, counted here from receipt at 13:39 UTC. Sources: `POL-SLA-01`, `SOP-BUG_REPORT`
4. **In the same reply, ask for the exact start time, browsers used, any error messages, recent changes on their side, and whether any data appears to be missing.** The report lacks these details, and confirmed data loss is its own trigger for immediate escalation. The escalation should not wait for the answers. Sources: `SOP-BUG_REPORT`
5. **Ask engineering whether there is a known incident or a recent release that could explain the blank pages, and whether other customers are affected.** No service status or incident information was in the evidence, and the answer would shape what the customer is told. Sources: none (agent judgement)
6. **Once the cause is known, consider a goodwill credit of up to one month's plan fee, after checking that none was given in the last six months.** The policy allows a credit only when the company was at fault and the customer was materially inconvenienced; fault is not yet established. Sources: `POL-GOODWILL-01`
7. **Open a separate billing check on INV-3001 and INV-3002, and keep it out of the outage reply until it is verified.** Both paid invoices have the same date, amount and description, which may mean December 2026 was charged twice. Sources: `INV-3001`, `INV-3002`

## Confidence

**high**

- The model rated its own confidence high: The customer record, the bug report guideline and the response time and escalation policies were all found and all support critical handling, although the technical cause is still unknown.

## Flags

None.

## Open questions

- What is causing the blank pages, and is there a known incident or are other customers affected? No service status source was in the evidence.
- When exactly did the problem start, and did anything change on the customer's side beforehand?
- Which browsers are affected, and are any error messages shown?
- Is any project data missing, or is this only a display problem?
- Are INV-3001 and INV-3002 a duplicate charge for December 2026, or is there a valid reason for both?
- Has the customer received a goodwill credit in the last six months? The retrieved records show none, but they may not be complete.

## Review history

None.
