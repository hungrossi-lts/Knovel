# Feedback report eval-e02

- Status: `pending_review`
- Received: 2027-01-01T13:39:20.820562+00:00 via `web_form`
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
- Rationale: The customer reports that PDF export "cuts off the last page of every report", a clear product defect. They have a workaround ("exporting twice") and describe it as "annoying" rather than blocking, so urgency is medium.

## Summary

The customer reports that PDF export cuts off the last page of every report. They can get around it by exporting twice, but find this annoying. The account is an active Team plan customer, and the history retrieved shows no earlier ticket for this problem. No escalation trigger is met on the available facts: the customer describes incomplete PDF output, not lost source data, and is not an enterprise customer blocked from working.

## Customer context

- Alder & Pine Architects is an active customer on the Team plan (annual, 12 seats), and has been a customer since 2022-09-05. (`CUST-1006`)
- The one past ticket retrieved, opened 2026-07-22, was an account access issue that is resolved and unrelated to PDF export. (`TKT-2010`)
- The annual Team plan renewal for 2026-2027 (USD 2,280.00, issued 2026-09-05) is paid. (`INV-3008`)

## References

- `SOP-BUG_REPORT`: The steps for handling a bug report and the triggers for escalating one.
- `POL-SLA-01`: The first response time for the Team tier, which is 1 business day.
- `POL-ESCALATION-01`: Checking whether on-call or account manager escalation applies; nothing in the feedback meets those conditions.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Open a new bug ticket and log it with engineering, including the Team plan tier, the symptom (last page missing from every exported PDF report) and the workaround (exporting twice).** The guideline calls for logging the bug with plan tier and reproduction steps after checking for an existing ticket, and the history retrieved shows none for this problem. Sources: `SOP-BUG_REPORT`, `CUST-1006`, `TKT-2010`
2. **Reply to the customer within 1 business day with the ticket reference and the response time for their tier, acknowledging the problem and the workaround they found.** The guideline requires giving the ticket reference and response time, and the Team tier has a first response time of 1 business day. Sources: `SOP-BUG_REPORT`, `POL-SLA-01`, `CUST-1006`
3. **In the same reply, ask which report types are affected, which browser and app version they use, when the problem started, and whether the second export always includes the last page. Ask for a sample PDF if they can share one.** The guideline asks for confirmation of what the customer was doing, what they expected and what happened, and the feedback leaves these details out. Sources: `SOP-BUG_REPORT`

## Confidence

**high**

- The model rated its own confidence high: The customer record, the bug report guideline and the response time policy were all found and point to the same standard handling, although the technical details of the bug are still to be confirmed.

## Flags

None.

## Open questions

- Which report types, browser and app version are affected, and when did the problem start?
- Does exporting a second time always produce the complete report?
- Is this already a known bug with a fix planned? The evidence does not include engineering's bug tracker.
- How do public holidays count towards the 1 business day response time? The feedback arrived on 1 January 2027, and the policy text does not say.

## Review history

None.
