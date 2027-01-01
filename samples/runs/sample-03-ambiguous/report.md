# Feedback report sample-03-ambiguous

- Status: `superseded`
- Received: 2026-12-31T10:05:00+00:00 via `chat`
- Customer identifier: `CUST-1003`
- Superseded by: `sample-03-ambiguous-r1`

## Feedback

```text
Honestly not sure this is worth the money anymore. Things keep going wrong.
```

## Classification

- Category: `churn_risk` (second candidate: `bug_report`)
- Urgency: `high`
- Sentiment: `negative`
- Classifier confidence: `low`
- Rationale: "Not sure this is worth the money anymore" hints at leaving, and "things keep going wrong" points to recurring problems, but the customer names no specific fault and does not say they are cancelling.

## Summary

A Pro customer, Foxglove Studio, says they are not sure the product is worth the money and that things keep going wrong, but they name no specific fault and do not say they are cancelling. Churn risk should lead: the message questions the value of the product, and open ticket TKT-2007 from 2026-12-15 shows they have already asked about exporting all their data and the cancellation notice period. Bug report is the second candidate: they have logged three different faults since October, and one of them, exports timing out on large projects (TKT-2006), is still open.

## Customer context

- Foxglove Studio is on the Pro plan (monthly, 8 seats), with an active account, and has been a customer since 2024-06-02. (`CUST-1003`)
- Open ticket from 2026-12-15: asked how to export all data and what the cancellation notice period is. (`TKT-2007`)
- Open ticket from 2026-11-27: exports time out on large projects. (`TKT-2006`)
- Resolved ticket from 2026-11-09: the seat count on an invoice did not match the account and was corrected. (`TKT-2005`)
- Resolved ticket from 2026-10-21: notifications were sent twice. (`TKT-2004`)
- Resolved ticket from 2026-10-04: dashboard widgets failed to load for two days. (`TKT-2003`)
- The December 2026 Pro plan invoice, issued 2026-12-02 for USD 232.00, is paid. (`INV-3004`)

## References

- `SOP-CHURN_RISK`: Order of handling: review tickets, acknowledge the specific problems without opening with an offer, fix or escalate open issues, then consider retention. Also the service review trigger of three or more tickets in ninety days.
- `SOP-BUG_REPORT`: Checking existing open tickets before logging a new bug, and what to record with engineering.
- `POL-CHURN-01`: When a retention offer is allowed and its size for Pro, and the rules on not obstructing cancellation and on data export for 30 days afterwards.
- `POL-GOODWILL-01`: Conditions and the six-month limit for a possible goodwill credit.
- `POL-SLA-01`: First response time for Pro: 2 business days.
- `POL-ESCALATION-01`: Confirming that account manager escalation for possible cancellation covers enterprise and team customers, not Pro.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Reply within 2 business days, acknowledging the specific problems on record (widgets, duplicate notifications, invoice seat count, export timeouts). Ask what has gone wrong most recently and whether they are thinking of cancelling. Do not open with an offer.** The churn guideline calls for acknowledging specific problems first, and the message leaves both the fault and the intent unclear. Two business days is the Pro first response time. Sources: `SOP-CHURN_RISK`, `POL-SLA-01`, `TKT-2003`, `TKT-2004`, `TKT-2005`, `TKT-2006`
2. **Check the status of the export timeout ticket TKT-2006 with engineering, and give the customer the ticket reference and an update.** Open issues should be resolved or escalated before any retention step. This fault could also hinder the full data export they asked about, though the records do not link the two. Sources: `SOP-CHURN_RISK`, `SOP-BUG_REPORT`, `TKT-2006`, `TKT-2007`
3. **Check whether TKT-2007 has been answered. If not, answer the data export and cancellation notice questions plainly, after confirming the notice period internally.** The ticket is still open, and policy says cancellation must not be obstructed and that data export remains available for 30 days after cancellation. The retrieved policies do not state the notice period. Sources: `TKT-2007`, `POL-CHURN-01`
4. **Flag the account for a service review.** Five tickets in the last ninety days exceeds the guideline's trigger of three or more. Sources: `SOP-CHURN_RISK`, `TKT-2003`, `TKT-2004`, `TKT-2005`, `TKT-2006`, `TKT-2007`
5. **If the customer still intends to leave once the open issues have been acknowledged and addressed, consider offering one month at 50 percent.** Policy allows this offer for Pro customers, but only after open issues have been dealt with. Sources: `POL-CHURN-01`, `SOP-CHURN_RISK`, `CUST-1003`
6. **Consider whether a goodwill credit of up to one month's plan fee is justified, after checking that none was given in the last six months.** Policy requires company fault and material inconvenience. The repeated faults may meet that, but the records do not establish it or show past credits. Sources: `POL-GOODWILL-01`, `TKT-2003`, `TKT-2006`

## Confidence

**low**

- The model rated its own confidence medium: The customer, guidelines and policies were all found and the ticket history supports churn risk, but the message is vague and states neither a specific fault nor an intention to cancel.
- The classifier could not settle on one category.

## Flags

- `ambiguous_classification`

## Open questions

- Is the customer thinking of cancelling, or do they mainly want the faults fixed? Their answer would settle churn_risk versus bug_report.
- What has gone wrong most recently: the open export timeouts in TKT-2006, or something not yet reported?
- Have TKT-2006 and TKT-2007 had a reply? The records do not show this.
- What is the cancellation notice period for a monthly Pro plan? The retrieved policies do not state it.
- Has this customer received a goodwill credit in the last six months? The records do not show this.
- I'm sorry things keep going wrong. Could you tell me what has been going wrong most recently, and whether you are thinking about cancelling or would like us to fix these problems first?

## Review history

None.
