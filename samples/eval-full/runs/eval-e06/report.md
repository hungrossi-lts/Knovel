# Feedback report eval-e06

- Status: `pending_review`
- Received: 2027-01-01T10:40:12.147527+00:00 via `web_form`
- Customer identifier: `CUST-1003`

## Feedback

```text
This is the fourth problem in three months. We are evaluating alternatives and will cancel at the end of the month unless things improve.
```

## Classification

- Category: `churn_risk`
- Urgency: `high`
- Sentiment: `negative`
- Classifier confidence: `high`
- Rationale: The customer says they are "evaluating alternatives and will cancel at the end of the month unless things improve", which is an explicit conditional cancellation. "Fourth problem in three months" shows recurring trouble, but no specific fault is described, so retention should drive handling.

## Summary

Foxglove Studio, a Pro customer, says this is their fourth problem in three months and that they will cancel at the end of the month unless things improve. They do not say what the latest problem is. Their history shows five tickets in the last 90 days, two still open: exports timing out on large projects (TKT-2006) and a question about exporting all data and the cancellation notice period (TKT-2007). The guideline is to acknowledge and address the open issues before making any retention offer.

## Customer context

- Foxglove Studio is an active customer on the Pro plan (monthly, 8 seats) and has been a customer since 2024-06-02. (`CUST-1003`)
- Dashboard widgets failed to load for two days; ticket opened 2026-10-04, resolved. (`TKT-2003`)
- Notifications were sent twice; ticket opened 2026-10-21, resolved. (`TKT-2004`)
- The seat count on an invoice did not match the account; ticket opened 2026-11-09, corrected and resolved. (`TKT-2005`)
- Exports time out on large projects; ticket opened 2026-11-27, still open. (`TKT-2006`)
- Asked how to export all data and what the cancellation notice period is; ticket opened 2026-12-15, still open. (`TKT-2007`)
- The December 2026 Pro plan invoice, issued 2026-12-02 for USD 232.00, is paid. (`INV-3004`)

## References

- `SOP-CHURN_RISK`: Order of handling (acknowledge specific problems, resolve or escalate open issues, then consider retention) and the service review trigger for three or more tickets in ninety days.
- `POL-CHURN-01`: When a retention offer is allowed, the Pro offer of one month at 50 percent, and the rules on honouring cancellation and 30-day data export.
- `POL-GOODWILL-01`: Conditions and limits for a possible goodwill credit.
- `POL-SLA-01`: First response time for Pro customers: 2 business days.
- `POL-ESCALATION-01`: Checking escalation routes: the account manager route covers enterprise and team customers, not Pro.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Reply within 2 business days, acknowledging the specific problems on record and asking what the latest problem is. Do not open with an offer.** The guideline calls for acknowledging specific problems first, and Pro customers are due a first response within 2 business days. The message does not name the current fault. Sources: `SOP-CHURN_RISK`, `POL-SLA-01`, `TKT-2003`, `TKT-2004`, `TKT-2005`, `TKT-2006`
2. **Chase the open export timeout ticket (TKT-2006) with the team responsible, and give the customer a status update once one is confirmed.** Open issues should be resolved or escalated before any retention step, and this fault has been open since 2026-11-27. Sources: `TKT-2006`, `SOP-CHURN_RISK`
3. **Answer the open question in TKT-2007: explain how to export all data, state that export remains available for 30 days after cancellation, and confirm the notice period once it has been verified.** The ticket is still open, and policy says cancellation must not be obstructed. Check whether the export timeout would affect a full export before giving instructions. Sources: `TKT-2007`, `TKT-2006`, `POL-CHURN-01`
4. **Flag the account for a service review.** Five tickets were opened in the ninety days before this message, above the trigger of three. Sources: `SOP-CHURN_RISK`, `TKT-2003`, `TKT-2004`, `TKT-2005`, `TKT-2006`, `TKT-2007`
5. **If the customer still intends to leave after the open issues have been acknowledged and addressed, consider offering one month at 50 percent.** Policy allows this offer for Pro customers, but only after open issues are dealt with. Sources: `POL-CHURN-01`, `SOP-CHURN_RISK`, `CUST-1003`
6. **Consider whether a goodwill credit of up to one month's plan fee is justified, after checking that none has been given in the past six months.** The recorded faults may meet the policy's conditions, but company fault and material inconvenience need an officer's assessment. Sources: `POL-GOODWILL-01`, `TKT-2003`, `TKT-2006`

## Confidence

**high**

- The model rated its own confidence high: The customer record, the churn guideline and the retention policy were all found and point the same way, although the customer does not name the latest problem.

## Flags

None.

## Open questions

- What is the "fourth problem"? It may be the export timeout in TKT-2006, which is the fourth ticket on file, but the customer does not say so.
- What is the cancellation notice period? The retrieved policies do not state one, and the customer asked in TKT-2007.
- Why are TKT-2006 and TKT-2007 still open, and has anyone replied to the customer on either?
- Does the export timeout also prevent the customer from exporting all their data? The records do not confirm a link.
- Has the customer received a goodwill credit in the past six months? None appears in the retrieved history, but that covers only tickets and recent invoices.

## Review history

None.
