# Feedback report sample-03-ambiguous

- Status: `pending_review`
- Received: 2027-01-04T10:05:00+00:00 via `chat`
- Customer identifier: `CUST-1003`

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

Foxglove Studio, a Pro customer, says they are not sure the product is worth the money and that things keep going wrong; they name no specific fault and do not say they are cancelling. Churn risk should lead: the doubt about value follows an open December ticket asking how to export all data and what the cancellation notice period is (TKT-2007), and four tickets in the last ninety days. The case for bug report is the phrase "things keep going wrong" and an open ticket about exports timing out on large projects (TKT-2006), but the message does not mention exports, so that link is an inference.

## Customer context

- Foxglove Studio is on the Pro plan (monthly, 8 seats), with an active account, and has been a customer since 2024-06-02. (`CUST-1003`)
- Open ticket from 2026-12-15: asked how to export all data and what the cancellation notice period is. (`TKT-2007`)
- Open ticket from 2026-11-27: exports time out on large projects. (`TKT-2006`)
- Resolved ticket from 2026-11-09: the seat count on an invoice did not match the account and was corrected. (`TKT-2005`)
- Resolved ticket from 2026-10-21: notifications were sent twice. (`TKT-2004`)
- Resolved ticket from 2026-10-04: dashboard widgets failed to load for two days. (`TKT-2003`)
- The December 2026 Pro plan invoice, issued 2026-12-02 for USD 232.00, is paid. (`INV-3004`)

## References

- `SOP-CHURN_RISK`: Order of handling (review tickets, acknowledge problems, fix open issues, then retention) and the service review trigger of three or more tickets in ninety days.
- `SOP-BUG_REPORT`: Confirming the fault details and checking open tickets before logging a new bug.
- `POL-CHURN-01`: When a retention offer is allowed, what a Pro customer may be offered, and the rules on cancellation and data export.
- `POL-GOODWILL-01`: Conditions and limits for a possible goodwill credit.
- `POL-SLA-01`: First response time for Pro: 2 business days.
- `POL-ESCALATION-01`: Checking account manager escalation: it covers enterprise and team customers, so it does not apply to this Pro customer.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Reply within 2 business days, acknowledging the recent problems by name, including the open export timeouts. Ask what has gone wrong most recently and whether they are considering cancelling. Do not open with an offer.** The churn guideline asks for specific acknowledgement before any offer, and the message does not say which problem prompted it. The Pro first response time is 2 business days. Sources: `SOP-CHURN_RISK`, `SOP-BUG_REPORT`, `POL-SLA-01`, `TKT-2006`
2. **Ask engineering for the status of TKT-2006 and press for a fix or workaround, then share the update with the customer.** The guideline says to resolve or escalate open issues first. This ticket has been open since 2026-11-27 and could also hinder the full data export the customer asked about. Sources: `TKT-2006`, `TKT-2007`, `SOP-CHURN_RISK`
3. **Check whether TKT-2007 was ever answered. If not, answer both questions plainly: how to export all data, and the notice period once confirmed. Mention that export remains available for 30 days after cancellation.** The ticket is still open, and policy says cancellation requests are honoured without obstruction. Sources: `TKT-2007`, `POL-CHURN-01`
4. **Flag the account for a service review.** Four tickets were opened in the ninety days before this message, above the trigger of three. TKT-2003 falls just outside the window. Sources: `SOP-CHURN_RISK`, `TKT-2004`, `TKT-2005`, `TKT-2006`, `TKT-2007`
5. **If the customer still intends to leave once the open issues have been acknowledged and addressed, consider offering one month at 50 percent.** Policy allows this offer for Pro customers, but only after the open issues are dealt with. Sources: `POL-CHURN-01`, `SOP-CHURN_RISK`
6. **Consider whether a goodwill credit of up to one month's plan fee is justified, after checking that none was given in the last six months.** The run of faults may qualify, but policy requires company fault and material inconvenience, and neither is established in the evidence. Sources: `POL-GOODWILL-01`, `TKT-2003`, `TKT-2004`, `TKT-2005`, `TKT-2006`

## Confidence

**low**

- The model rated its own confidence medium: The customer, guideline and policies were all found and support churn risk, but the message names no fault and states no decision to cancel, so its cause is inferred from ticket history.
- The classifier could not settle on one category.

## Flags

- `ambiguous_classification`

## Open questions

- Which problem prompted this message, and is it the export timeout in TKT-2006 or something new? A specific fault with no intent to leave would favour bug report.
- Is the customer actually considering cancelling? A yes would settle churn risk as the lead category.
- What is the cancellation notice period? The retrieved evidence does not state it.
- Has anyone replied to the customer on TKT-2006 or TKT-2007? The evidence shows only that both are open.
- Has the customer received a goodwill credit in the last six months? None appears in the evidence, but the history may not record credits.
- I'm sorry things keep going wrong. Could you tell me what has been happening, including the most recent problem and roughly when it occurred, and whether you are thinking about cancelling?

## Review history

None.
