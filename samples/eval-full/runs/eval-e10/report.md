# Feedback report eval-e10

- Status: `pending_review`
- Received: 2027-01-01T10:41:47.945896+00:00 via `web_form`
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
- Rationale: The customer says the invoice "shows 30 seats but we only have 22 users" and asks to "refund the difference", which is a claimed overcharge, so money may have been taken wrongly.

## Summary

The sender says their invoice shows 30 seats although they have only 22 users, and asks for the invoice to be corrected and the difference refunded. They gave no account name, invoice number, date or amount. The lookup on the submitting email, finance@unknown-co.example, found no customer record, so the overcharge claim is unverified. Whether a refund is due depends on the seat count on the account, which cannot be checked until the customer is identified.

## Customer context

None.

## References

- `SOP-BILLING_ISSUE`: Order of work: confirm the charge on the invoice, compare it with the plan and seat count, then refund or explain, and confirm the outcome in writing.
- `POL-REFUND-01`: Refund rules: charges made in error are refunded in full with no time limit, other requests are accepted within 30 days of the invoice date, and officers may approve up to USD 500.
- `POL-PRIVACY-01`: No account details may be shared with anyone who has not passed identity verification.
- `POL-ACCOUNT-01`: Identity checks required before account details are changed: two of the email on file, the last invoice amount, or a code sent to the registered phone.
- `POL-ESCALATION-01`: Route to the billing team lead if the refund is above the officer limit or is a repeat refund.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Identify the customer: reply asking for the account name or customer id, the email on file, and the invoice number and date, without sharing any account details or promising a refund.** The submitting email matched no record, and the invoice cannot be looked up until the account is known. Sources: `SOP-BILLING_ISSUE`, `POL-PRIVACY-01`
2. **After identifying the customer, verify the sender's identity using two of: the email on file, the last invoice amount, or a code sent to the registered phone.** Account details cannot be shared without identity verification, and two identifiers are required before account details are changed. Sources: `POL-ACCOUNT-01`, `POL-PRIVACY-01`
3. **After identifying the customer, compare the disputed invoice with the plan and seat count on the account, and check for refunds in the past twelve months.** This shows whether the 30 seats were billed wrongly and who would need to approve any refund. Sources: `SOP-BILLING_ISSUE`, `POL-REFUND-01`
4. **After identifying the customer and checking the invoice, propose a full refund of the excess if the charge was made in error, sending it to the billing team lead if it is above USD 500 or follows another refund within twelve months. If the charge is correct, explain it and check whether the request falls within 30 days of the invoice date.** The policy treats charges made in error differently from other refund requests, and sets the approval limits. Sources: `POL-REFUND-01`, `SOP-BILLING_ISSUE`, `POL-ESCALATION-01`
5. **After identifying the customer and settling the outcome, record it on the ticket and confirm it to the customer in writing.** The billing guideline requires both steps. Sources: `SOP-BILLING_ISSUE`

## Confidence

**medium**

- The model rated its own confidence medium: The billing guideline and refund policy clearly cover this request, but the customer was not found and the overcharge claim could not be checked.
- The customer was looked up and not found.

## Flags

- `customer_not_found`

## Open questions

- Which account does the sender belong to, and are they authorised to act for it?
- What are the invoice number, date and amount?
- How many seats are on the account: 30, 22 or another number?
- Does billing for more seats than there are active users count as a charge made in error? The refund policy does not say.
- Has the customer received a refund in the past twelve months?
- What plan tier is the customer on? The first response target depends on it.

## Review history

None.
