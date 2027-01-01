# Feedback report eval-e08

- Status: `pending_review`
- Received: 2027-01-01T13:41:39.474273+00:00 via `web_form`
- Customer identifier: `CUST-1006`

## Feedback

```text
I changed my email address and now the password reset never arrives. I am locked out of the owner account.
```

## Classification

- Category: `account_access`
- Urgency: `high`
- Sentiment: `negative`
- Classifier confidence: `high`
- Rationale: The customer says they are "locked out of the owner account" because the "password reset never arrives" after an email change, which is lost access; the message does not say that all work has stopped or data is exposed, so high rather than critical.

## Summary

The customer says they changed their email address, the password reset email never arrives, and they are locked out of the owner account. The submission is linked to CUST-1006, Alder & Pine Architects, an active Team customer, but nothing in the evidence shows the requester's identity has been verified for this request. An earlier ticket, TKT-2010 from July 2026, records the same kind of lockout after an email change, resolved once identity was verified. The message does not mention a takeover, but the officer should confirm that the owner made the email change.

## Customer context

- Alder & Pine Architects is on the Team plan (annual, 12 seats) and has been a customer since 2022-09-05. (`CUST-1006`)
- The account status is active, not suspended. (`CUST-1006`)
- The email on file is office@alderpine.example; the record does not show whether this is the old or the new address. (`CUST-1006`)
- On 2026-07-22 a ticket was opened because the owner was locked out after changing email; it was resolved after identity was verified and access restored. (`TKT-2010`)
- The invoice issued 2026-09-05 for the annual Team renewal was USD 2,280.00 and is paid. (`INV-3008`)

## References

- `SOP-ACCOUNT_ACCESS`: Order of handling: verify identity first, check for suspension, follow the recovery policy, and escalate a suspected takeover to security.
- `POL-ACCOUNT-01`: The identity checks required before restoring access or changing account details: two of email on file, last invoice amount, or a code to the registered phone.
- `POL-PRIVACY-01`: Not sharing account details with the requester until they pass verification.
- `POL-SLA-01`: First response target of 1 business day for Team customers.
- `POL-ESCALATION-01`: Sending security concerns to the on-call engineer and recording who the escalation went to and why.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Reply within 1 business day asking the requester to verify their identity with two of: the email on file, the last invoice amount, or a code sent to the registered phone. Ask them to supply the details, and do not state the email on file or the invoice amount in the reply.** Policy requires two checks before access is restored, and account details cannot be shared with someone who is unverified. Team customers are due a first response within 1 business day. Sources: `POL-ACCOUNT-01`, `POL-PRIVACY-01`, `SOP-ACCOUNT_ACCESS`, `POL-SLA-01`, `INV-3008`
2. **Once identity is verified, confirm with the owner that they made the email change themselves, and when.** An email change followed by a lockout can also fit an account takeover, although the message does not suggest one. Sources: `SOP-ACCOUNT_ACCESS`
3. **If the owner did not make the change, or verification raises doubts, escalate to security through the on-call engineer and record who it went to and why.** A suspected takeover must be escalated to security immediately, and security concerns go to the on-call engineer. Sources: `SOP-ACCOUNT_ACCESS`, `POL-ESCALATION-01`
4. **After verification, check which address the account now holds and whether reset emails were sent or bounced, then correct the address if needed and restore access under the recovery policy.** The evidence does not show why the reset email is not arriving, and access or account details may only be changed after verification. Sources: `POL-ACCOUNT-01`, `CUST-1006`
5. **Review TKT-2010 alongside this case and consider asking engineering whether changing the owner email disrupts password resets.** This is the second reported lockout after an email change on this account, which may point to an underlying fault; the earlier ticket gives no root cause. Sources: `TKT-2010`

## Confidence

**high**

- The model rated its own confidence high: The customer record, the account access guideline and the recovery policy were all found and agree on verifying identity before restoring access, though the cause of the missing reset email is unknown.

## Flags

None.

## Open questions

- Is the requester the account owner? No identity verification is recorded for this request.
- When was the email changed, and by whom?
- Is the email on file the old address or the new one?
- Were the password reset emails sent, and did any bounce or go to the old address?
- Is there a registered phone for the account? None appears in the record, so the phone code check may not be available.
- What caused the earlier lockout in TKT-2010, and is this the same fault?

## Review history

None.
