# Feedback report eval-e02

- Status: `pending_review`
- Received: 2027-01-01T10:38:52.954220+00:00 via `web_form`
- Customer identifier: `CUST-1006`

## Feedback

```text
The PDF export cuts off the last page of every report. We can get around it by exporting twice, but it is annoying.
```

## Classification

- Category: `bug_report`
- Urgency: `medium`
- Sentiment: `negative`
- Classifier confidence: `high`
- Rationale: The customer reports that PDF export "cuts off the last page of every report", which is a product defect; they "can get around it by exporting twice", so it has a workaround and does not block them.

## Summary

Alder & Pine Architects, a Team plan customer with 12 seats, reports that PDF export cuts off the last page of every report. They can work around it by exporting twice, but find this annoying. No earlier ticket about PDF export appears in the retrieved history, and none of the retrieved escalation triggers appear to be met.

## Customer context

- Alder & Pine Architects is on the Team plan (annual, 12 seats) with an active account. (`CUST-1006`)
- Customer since 2022-09-05. (`CUST-1006`)
- The only past ticket retrieved is an account lockout opened 2026-07-22, now resolved and unrelated to PDF export. (`TKT-2010`)
- The annual Team plan renewal for 2026-2027 (USD 2,280, issued 2026-09-05) is paid. (`INV-3008`)

## References

- `SOP-BUG_REPORT`: Steps for handling the bug report and checking its escalation triggers.
- `POL-SLA-01`: First response time for the Team tier: 1 business day.
- `POL-ESCALATION-01`: Checking whether escalation is required; the feedback mentions no data loss, security concern, outage or intention to cancel.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Log the bug with engineering, noting the Team plan tier, the missing last page on every PDF export and the export-twice workaround.** The guideline calls for logging the bug with plan tier and any reproduction steps, and no existing ticket for this problem was found in the retrieved history. Sources: `SOP-BUG_REPORT`, `CUST-1006`
2. **Reply to the customer within 1 business day of receipt (2027-01-01 10:38 UTC) with the ticket reference and the response time for their tier.** The guideline requires sharing both, and the Team tier has a first response time of 1 business day. Sources: `SOP-BUG_REPORT`, `POL-SLA-01`, `CUST-1006`
3. **In the same reply, ask for the browser or app version, the report type and length, when the problem started, whether all users are affected, and whether the second export comes out complete.** The guideline asks to confirm what the customer was doing, what they expected and what happened; the feedback leaves out these details, which would help engineering reproduce the problem. Sources: `SOP-BUG_REPORT`

## Confidence

**high**

- The model rated its own confidence high: The customer record, the bug report guideline and the response time policy were all found and point the same way, though some reproduction details are missing.

## Flags

None.

## Open questions

- Is this already a known bug, and is a fix planned? The evidence does not include engineering's bug tracker.
- Does exporting twice produce a complete second file, or does the customer do something else to recover the last page?
- Which browser or app version, report types and report lengths are affected, and when did the problem start?
- Are all 12 seats affected or only some users?
- Does 2027-01-01 count as a business day for the response time? The retrieved policy does not define business days or holidays.

## Review history

None.
