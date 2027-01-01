# Feedback report eval-e08

- Status: `pending_review`
- Received: 2027-01-01T10:41:07.955535+00:00 via `web_form`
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
- Rationale: The customer says they are "locked out of the owner account" because the password reset "never arrives" after an email change, which is lost access; nothing in the message says all work has stopped or that data is lost or exposed, so it is high rather than critical.

## Summary

A customer writing under the Alder & Pine Architects account (Team plan, active) says they changed their email address, no longer receive password reset messages, and are locked out of the owner account. A similar lockout after an email change was resolved in July 2026 (TKT-2010), so this looks like a repeat. The requester's identity has not been shown to be verified, and it must be before the account is discussed or access restored. Nothing in the message explicitly points to a takeover, but the officer should confirm the owner made the email change.

## Customer context

- The account is Alder & Pine Architects, on the Team plan (annual, 12 seats), customer since 2022-09-05. (`CUST-1006`)
- The account status is active, not suspended. (`CUST-1006`)
- The email on file is office@alderpine.example; the record does not show whether this is the old or new address. (`CUST-1006`)
- A ticket opened 2026-07-22 records the owner locked out after changing email; identity was verified and access restored. (`TKT-2010`)
- The annual renewal invoice issued 2026-09-05 is paid; its amount can serve as an identity check, so ask the requester for it rather than stating it. (`INV-3008`)

## References

- `SOP-ACCOUNT_ACCESS`: Order of handling: verify identity, check for suspension, follow the recovery policy, and escalate a suspected takeover to security immediately.
- `POL-ACCOUNT-01`: The two-of-three identity check required before restoring access or changing account details.
- `POL-PRIVACY-01`: Not sharing account details with anyone who has not passed identity verification.
- `POL-SLA-01`: First response time of 1 business day for the Team tier.
- `POL-ESCALATION-01`: Routing a security concern to the on-call engineer and recording who it went to and why.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Verify the requester's identity using two of: the email on file, the last invoice amount, or a code sent to the registered phone. Ask the requester to supply the invoice amount, and do not reveal it or other account details.** Policy requires two checks before access is restored or details are changed, and nothing retrieved shows this has been done. Sources: `POL-ACCOUNT-01`, `SOP-ACCOUNT_ACCESS`, `POL-PRIVACY-01`, `INV-3008`
2. **Send a first response within 1 business day of receipt that acknowledges the lockout and asks for the verification items, without disclosing account details.** The Team tier has a 1 business day first response time, and unverified requesters may not be given account details. Sources: `POL-SLA-01`, `CUST-1006`, `POL-PRIVACY-01`
3. **After verification, confirm with the owner that they made the email change and when. If they did not, or a takeover is otherwise suspected, escalate to security immediately and record who it went to and why.** An email change followed by a lockout could fit a takeover, although the message gives no explicit sign of one. Sources: `SOP-ACCOUNT_ACCESS`, `POL-ESCALATION-01`
4. **Once identity is verified and no takeover is suspected, restore access under the account recovery policy and confirm the correct email address is on the account. Do not change the account owner on the strength of an email alone.** The account is active, so the recovery policy for lockouts applies rather than the reinstatement route. Sources: `POL-ACCOUNT-01`, `SOP-ACCOUNT_ACCESS`, `CUST-1006`
5. **Ask the product or engineering team to check why password resets fail after an email change, citing the earlier ticket.** The same kind of lockout was recorded in July 2026 and that ticket gives no root cause, so restoring access alone may not prevent another. Sources: `TKT-2010`

## Confidence

**high**

- The model rated its own confidence high: The customer record, the account access guideline and the recovery policy were all found and point to the same verify-then-restore route, though the cause of the missing reset emails is unknown.

## Flags

None.

## Open questions

- Is the requester the account owner? Nothing retrieved shows their identity has been verified.
- Did the owner make the email change, when, and to what address?
- Is office@alderpine.example the old or the new address, and where are the reset emails being sent?
- Is a phone registered on the account for a verification code?
- Is this the same fault as in TKT-2010, and what caused it then?
- Are other users on the account affected, or only the owner login?

## Review history

None.
