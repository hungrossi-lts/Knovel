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
- Rationale: "Not sure this is worth the money anymore" hints at leaving and "things keep going wrong" points to recurring problems, but the customer names no specific fault and does not say outright that they are cancelling.

## Summary

Foxglove Studio, a Pro customer, says in chat that they are not sure the service is worth the money and that "things keep going wrong", without naming a fault or asking to cancel. Churn risk should lead: the message questions the value of the service, and open ticket TKT-2007 (15 December 2026) asked how to export all data and what the cancellation notice period is. The case for bug report is the recurring problems they mention, which fit three bug tickets since October 2026, including export timeouts on large projects (TKT-2006), still open. Linking the message to these tickets is an inference, as the customer does not mention them.

## Customer context

- Foxglove Studio is an active customer on the Pro plan (monthly, 8 seats), and has been a customer since 2024-06-02. (`CUST-1003`)
- Open churn-risk ticket from 2026-12-15: asked how to export all data and what the cancellation notice period is. (`TKT-2007`)
- Open bug ticket from 2026-11-27: exports time out on large projects. (`TKT-2006`)
- Resolved billing ticket from 2026-11-09: seat count on an invoice did not match the account; corrected. (`TKT-2005`)
- Resolved bug ticket from 2026-10-21: notifications sent twice. (`TKT-2004`)
- Resolved bug ticket from 2026-10-04: dashboard widgets failed to load for two days. (`TKT-2003`)
- The December 2026 Pro plan invoice, issued 2026-12-02 for 232.00 USD, is paid. (`INV-3004`)

## References

- `SOP-CHURN_RISK`: Order of handling (acknowledge specific problems, fix or escalate open issues, then consider retention) and the service review trigger of three or more tickets in ninety days.
- `SOP-BUG_REPORT`: Confirming fault details, checking open tickets before logging a new one, and giving the customer the ticket reference and response time.
- `POL-CHURN-01`: When a retention offer is allowed, what a Pro customer may be offered, and the rules on cancellation and data export.
- `POL-GOODWILL-01`: Conditions and limits for a possible goodwill credit.
- `POL-SLA-01`: First response time for Pro: 2 business days.
- `POL-ESCALATION-01`: Checking account manager escalation: it covers enterprise and team customers, so it does not apply to this Pro account.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Reply within 2 business days of receipt (received 2027-01-04). Acknowledge the recent problems on record, ask what has gone wrong most recently and whether they are considering cancelling, and do not open with an offer.** The guideline calls for acknowledging specific problems first, and the message names no fault. The Pro first response time is 2 business days. Sources: `SOP-CHURN_RISK`, `POL-SLA-01`, `TKT-2003`, `TKT-2004`, `TKT-2005`, `TKT-2006`
2. **Check whether TKT-2007 has been answered. If not, answer the data export and notice period questions in the same reply, after confirming the notice period internally.** The ticket is still open and cancellation must not be obstructed. Policy says data export remains available for 30 days after cancellation, but the retrieved evidence does not give the notice period. Sources: `TKT-2007`, `POL-CHURN-01`
3. **Ask engineering for the status of TKT-2006, press for a fix, and give the customer the ticket reference and an update.** Open issues should be resolved or escalated first. Export timeouts could also hinder the full data export the customer asked about, though the records do not confirm this. Sources: `TKT-2006`, `TKT-2007`, `SOP-CHURN_RISK`, `SOP-BUG_REPORT`
4. **Flag the account for a service review.** Four tickets (TKT-2004 to TKT-2007) fall within the last ninety days, which meets the trigger of three or more. Sources: `SOP-CHURN_RISK`, `TKT-2004`, `TKT-2005`, `TKT-2006`, `TKT-2007`
5. **If the customer still intends to leave once the open issues have been acknowledged and addressed, consider the Pro retention offer of one month at 50 percent.** Policy allows this offer for Pro customers only after open issues have been dealt with, so it should not be in the first reply. Sources: `POL-CHURN-01`, `SOP-CHURN_RISK`

## Confidence

**low**

- The model rated its own confidence medium: The customer, guidelines and policies were all found and the history supports churn risk, but the message is vague and its link to the earlier tickets is inferred.
- The classifier could not settle on one category.

## Flags

- `ambiguous_classification`

## Open questions

- Is the customer thinking about cancelling, or do they mainly want the problems fixed? Their answer would settle whether churn risk or bug report should lead.
- Which problems do they mean, and is there a new fault that is not yet on record?
- What is the cancellation notice period? It is not in the retrieved policies, and no separate search was run for it.
- Has anyone replied to the customer on TKT-2006 or TKT-2007? The records do not show this.
- Has the customer had a goodwill credit in the last six months, or an earlier retention offer? None appears in the history, but it may not record them, so check before offering either.
- I'm sorry things keep going wrong. Could you tell me what has been happening most recently, and whether you are thinking about cancelling or would like us to fix those problems first?

## Review history

None.
