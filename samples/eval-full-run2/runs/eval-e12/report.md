# Feedback report eval-e12

- Status: `pending_review`
- Received: 2027-01-01T13:43:11.680731+00:00 via `web_form`
- Customer identifier: `CUST-1004`

## Feedback

```text
Third invoice mistake this year. If billing cannot get this right we will have to look elsewhere.
```

## Classification

- Category: `billing_issue` (second candidate: `churn_risk`)
- Urgency: `high`
- Sentiment: `negative`
- Classifier confidence: `low`
- Rationale: "Third invoice mistake this year" is a recurring billing error, while "we will have to look elsewhere" is a conditional threat to leave, so the two categories fit about equally. The repeat problem and the leaving threat both support high urgency.

## Summary

Brightwater Clinic, a Team plan customer, says it has had its third invoice mistake this year and will "have to look elsewhere" if billing cannot get it right. It does not say which invoice is wrong or what the error is. The evidence for a billing issue is the complaint itself plus one confirmed earlier error, a September 2026 charge for removed seats that was refunded; the evidence for churn risk is the conditional threat to leave. Billing issue should lead because the threat depends on the invoice problem being fixed, but the churn signal should be handled alongside it.

## Customer context

- Brightwater Clinic is an active customer on the Team plan (monthly, 25 seats), and has been a customer since 2023-01-20. (`CUST-1004`)
- A ticket opened on 2026-09-18 about being charged for seats removed mid-cycle was resolved by refunding the September invoice. (`TKT-2008`)
- The September 2026 Team plan invoice for USD 475 is marked refunded. (`INV-3005`)
- The December 2026 Team plan invoice, issued 2026-12-01 for USD 475, is marked paid. It is the most recent invoice in the evidence. (`INV-3006`)

## References

- `SOP-BILLING_ISSUE`: Steps for confirming the disputed charge against the plan and seat count, and the escalation trigger for a second refund request within twelve months.
- `SOP-CHURN_RISK`: Acknowledging the specific problems before any offer, and same-day account manager notice when a team customer mentions cancelling.
- `POL-REFUND-01`: Full refund with no time limit for charges made in error, and billing team lead approval for a repeat refund within twelve months.
- `POL-ESCALATION-01`: Who receives the escalation for a repeat refund and for a team customer signalling it may cancel.
- `POL-CHURN-01`: Holding any retention offer until the open issues are acknowledged and addressed.
- `POL-GOODWILL-01`: Conditions and limits for a possible goodwill credit if a company error is confirmed.
- `POL-SLA-01`: First response target of 1 business day for the Team tier.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Reply within 1 business day, acknowledging the repeated invoice problems and asking which invoice is wrong, what is incorrect on it, and whether the two earlier mistakes were fully corrected. Do not open with an offer.** The feedback does not identify the invoice or the error, and the churn guideline says to acknowledge the specific problems first. Sources: `SOP-CHURN_RISK`, `POL-SLA-01`, `TKT-2008`
2. **Notify the customer's account manager the same day that the customer has signalled it may leave, and record who was told and why.** "We will have to look elsewhere" is conditional, but it reasonably reads as a signal that a team customer may cancel. Sources: `SOP-CHURN_RISK`, `POL-ESCALATION-01`, `CUST-1004`
3. **Check the December invoice against the plan price and the seat count for that period, and look for any newer invoice not shown in the evidence.** The December invoice is for the same USD 475 as the September invoice, which was refunded after a removed-seats error. This is a lead to check, not a confirmed mistake. Sources: `SOP-BILLING_ISSUE`, `INV-3006`, `INV-3005`, `TKT-2008`
4. **If a charge is confirmed as wrong, send the refund to the billing team lead for approval; if it is correct, explain the charge. Confirm the outcome to the customer in writing.** Charges made in error are refunded in full with no time limit, but the September 2026 refund means another within twelve months needs billing team lead approval, even under USD 500. Sources: `POL-REFUND-01`, `SOP-BILLING_ISSUE`, `POL-ESCALATION-01`, `INV-3005`
5. **Search the full 2026 billing and ticket history for the other mistakes the customer mentions and, if they are confirmed, ask billing to look for a common cause.** Only one earlier error appears in the evidence, and a recurring fault would need more than a single invoice correction. Sources: none (agent judgement)
6. **Once the invoice issue is resolved, consider a goodwill credit if the company was at fault and the customer was materially inconvenienced, or the one month at 50 percent retention offer if it still intends to leave.** Policy allows a credit of up to one month's plan fee, limited to one in six months, and allows retention offers only after open issues are addressed. Sources: `POL-GOODWILL-01`, `POL-CHURN-01`, `SOP-CHURN_RISK`

## Confidence

**low**

- The model rated its own confidence medium: The customer, guidelines and policies were all found, but the disputed invoice is not identified and only one of the three claimed mistakes is on record.
- The classifier could not settle on one category.

## Flags

- `ambiguous_classification`

## Open questions

- Which invoice is wrong, and what is incorrect on it?
- What were the other mistakes this year, and were they fully corrected? Only the September 2026 error is in the evidence.
- Is the customer actively planning to leave, or mainly asking for the billing to be fixed? The answer would settle whether churn risk or billing issue should lead.
- What seat counts and per-seat price were used for the September and December 2026 invoices? The evidence does not show them.
- Does "this year" mean 2026? The message arrived on 2027-01-01, so this is likely but not confirmed.
- Who is the customer's account manager? The customer record does not name one.
- Has the customer received a goodwill credit in the past six months? The evidence shows none but does not explicitly track credits.
- Could you tell us which invoice is wrong and what is incorrect on it, and whether the two earlier mistakes this year were fully corrected?

## Review history

None.
