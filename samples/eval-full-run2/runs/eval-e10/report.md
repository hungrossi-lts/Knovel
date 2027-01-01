# Feedback report eval-e10

- Status: `pending_review`
- Received: 2027-01-01T13:42:19.387363+00:00 via `web_form`
- Customer identifier: `finance@unknown-co.example`

## Feedback

```text
Our invoice shows 30 seats but we only have 22 users. Please correct it and refund the difference.
```

## Classification

- Category: `billing_issue`
- Urgency: `high`
- Sentiment: `negative`
- Classifier confidence: `high`
- Rationale: The customer says the "invoice shows 30 seats but we only have 22 users" and asks to "refund the difference", which is a claimed overcharge, so money may have been taken wrongly.

## Summary

The sender says their invoice shows 30 seats although they have only 22 users, and asks for the invoice to be corrected and the difference refunded. They gave no invoice number, date, amount or company name, and the email finance@unknown-co.example matched no customer record. The overcharge is therefore unconfirmed: the invoice could be wrong, or it could be correct if 30 seats were purchased and only 22 are in use.

## Customer context

None.

## References

- `SOP-BILLING_ISSUE`: Steps for confirming the charge, comparing it with the plan and seat count, and recording the outcome, plus the escalation triggers.
- `POL-REFUND-01`: Refund conditions for charges made in error and other requests, the USD 500 officer limit, and the rule on repeat refunds within twelve months.
- `POL-ACCOUNT-01`: Identity checks required before changing account details.
- `POL-PRIVACY-01`: Not sharing account details with a sender who has not passed identity verification.
- `POL-ESCALATION-01`: Escalation route to the billing team lead for refunds above the officer limit or repeat refunds.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Identify the customer: reply asking for the customer id or the email on the account, and the invoice number, date and amount, then verify their identity. Do not share any account details until verification is passed.** The sender's email matched no customer record, and account details may not be shared with anyone who has not passed identity verification. Sources: `POL-ACCOUNT-01`, `POL-PRIVACY-01`
2. **Once the customer is identified and verified, look up the invoice in question and compare its 30 seats with the plan and seat count on the account.** The guideline requires confirming the charge against the account before deciding whether it is wrong. Sources: `SOP-BILLING_ISSUE`
3. **After identifying the customer and checking the invoice, if the charge is wrong, propose a full refund of the amount charged in error and a corrected invoice. Send it to the billing team lead if it exceeds USD 500 or the customer has had a refund in the past twelve months.** Charges made in error are refunded in full with no time limit, but larger or repeat refunds need billing team lead approval. Sources: `POL-REFUND-01`, `SOP-BILLING_ISSUE`, `POL-ESCALATION-01`
4. **After identifying the customer and checking the invoice, if the charge is correct, explain it to them. If they still want a refund, check whether the request falls within 30 days of the invoice date.** The guideline calls for explaining a correct charge, and refund requests not based on an error are accepted only within 30 days of the invoice date. Sources: `SOP-BILLING_ISSUE`, `POL-REFUND-01`
5. **Once the customer is identified and the outcome decided, record it on the ticket and confirm it to the customer in writing.** This is the closing step of the billing guideline. Sources: `SOP-BILLING_ISSUE`

## Confidence

**low**

- The model rated its own confidence low: The billing guideline and refund policy were found, but no customer record or invoice was, so the claimed overcharge cannot be checked.
- The customer was looked up and not found.

## Flags

- `customer_not_found`

## Open questions

- Which customer account does this sender belong to, and are they authorised to act on it?
- Which invoice is in dispute, and what are its number, date and amount?
- Is billing based on purchased seats or active users? The retrieved evidence does not say.
- How many seats does the account's plan include, and did the seat count change before the invoice was issued?
- Has the customer received a refund in the past twelve months, and would this one exceed USD 500?
- What is the customer's plan tier? It sets the first response time under POL-SLA-01.

## Review history

None.
