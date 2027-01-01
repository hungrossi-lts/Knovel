# Feedback report eval-e12

- Status: `pending_review`
- Received: 2027-01-01T10:42:40.880459+00:00 via `web_form`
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
- Rationale: "Third invoice mistake this year" is a recurring billing problem, while "we will have to look elsewhere" is a conditional threat to leave, so the two categories fit about equally.

## Summary

Brightwater Clinic, a Team plan customer, says it has had its third invoice mistake this year and will "have to look elsewhere" if billing cannot get it right; it does not say which invoice is wrong or what the error is. Evidence for billing_issue: the complaint is about repeated invoice errors, and the records confirm one, a September 2026 charge for removed seats that was refunded. Evidence for churn_risk: the customer makes a conditional threat to leave, which reasonably counts as a signal that it may cancel. Billing_issue should lead because the threat depends on the invoice problem being fixed, but the churn signal still warrants telling the account manager.

## Customer context

- Brightwater Clinic is an active customer on the Team plan (monthly, 25 seats). (`CUST-1004`)
- Customer since 2023-01-20. (`CUST-1004`)
- A billing ticket opened 2026-09-18 concerned a charge for seats removed mid-cycle; it was resolved by refunding the September invoice. (`TKT-2008`)
- The September 2026 invoice, issued 2026-09-01 for USD 475, is marked refunded. (`INV-3005`)
- The December 2026 invoice, issued 2026-12-01 for USD 475, is marked paid and is the most recent invoice in the evidence; nothing confirms it is the disputed one. (`INV-3006`)

## References

- `SOP-BILLING_ISSUE`: Steps for confirming and checking the disputed charge, and the escalation trigger for a second refund request within twelve months.
- `SOP-CHURN_RISK`: Acknowledging the specific problems before any offer, and same-day account manager notice when a team customer mentions cancelling.
- `POL-REFUND-01`: Full refund of charges made in error, and billing team lead approval because of the September 2026 refund.
- `POL-ESCALATION-01`: Routing repeat refunds to the billing team lead and the cancellation signal to the account manager.
- `POL-GOODWILL-01`: Conditions and limits for a possible goodwill credit if the company was at fault.
- `POL-CHURN-01`: Timing and size of any retention offer to a team customer.
- `POL-SLA-01`: First response target of 1 business day for the Team tier.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Reply within 1 business day of the 2027-01-01 submission, acknowledging the repeated invoice problems and the confirmed September error, and asking which invoice is wrong, what it should have shown, and which other invoices were affected. Do not open with an offer.** The feedback does not identify the invoice or the error, and the churn guideline calls for acknowledging specific problems first. Sources: `POL-SLA-01`, `SOP-CHURN_RISK`, `TKT-2008`
2. **Notify the customer's account manager the same day about the conditional threat to leave, and record who was told and why.** A team customer signalling it may cancel goes to the account manager; "we will have to look elsewhere" is conditional but reasonably counts as such a signal. Sources: `SOP-CHURN_RISK`, `POL-ESCALATION-01`, `CUST-1004`
3. **Check the December 2026 invoice against the plan price and the seat count at the time, including whether the seats removed in September were still being billed.** It is the most recent invoice in the evidence and has the same amount as the refunded September invoice, which may or may not indicate a repeat of that error. Sources: `SOP-BILLING_ISSUE`, `INV-3006`, `INV-3005`, `TKT-2008`
4. **If a charge is confirmed wrong, send the refund to the billing team lead for approval, then confirm the outcome to the customer in writing.** Charges made in error are refunded in full, but the September 2026 refund falls within the past twelve months, so another needs team lead approval even below USD 500. Sources: `POL-REFUND-01`, `POL-ESCALATION-01`, `SOP-BILLING_ISSUE`, `INV-3005`
5. **Ask billing to review all of the customer's 2026 invoices for other errors and a common cause.** The customer reports three mistakes but the evidence confirms only one, and a recurring cause would need fixing to prevent another. Sources: none (agent judgement)
6. **Once the billing issue is addressed, consider a goodwill credit if the company was at fault and the customer was materially inconvenienced, or a retention offer of one month at 50 percent if it still intends to leave.** Both are available to a team customer only when their conditions are met, and the retention offer must wait until open issues are acknowledged and addressed. Sources: `POL-GOODWILL-01`, `POL-CHURN-01`, `SOP-CHURN_RISK`

## Confidence

**low**

- The model rated its own confidence medium: The customer, guidelines and policies were all found, but the disputed invoice and error are unknown, only one of the three claimed mistakes is confirmed, and the category is split.
- The classifier could not settle on one category.

## Flags

- `ambiguous_classification`

## Open questions

- Which invoice is wrong, and what should it have shown?
- Which are the other mistakes the customer counts this year? The evidence confirms only the September 2026 error, and the history may be incomplete.
- Is the customer actively considering cancelling, or mainly asking for the invoice to be corrected? The answer would settle whether churn_risk or billing_issue should lead.
- What were the per-seat price and the billed seat count for December 2026? The evidence does not show them, so the USD 475 charge cannot be verified.
- Does the customer want a refund, a corrected invoice, or something else?
- Who is the customer's account manager? The evidence does not name one.
- Has the customer received a goodwill credit in the past six months? None appears in the evidence.
- Which invoice is wrong, and what should it have shown, so we can correct it and look into why this keeps happening?

## Review history

None.
