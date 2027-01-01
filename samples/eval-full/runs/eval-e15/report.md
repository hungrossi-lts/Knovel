# Feedback report eval-e15

- Status: `pending_review`
- Received: 2027-01-01T10:43:59.231742+00:00 via `web_form`
- Customer identifier: `CUST-1006`

## Feedback

```text
I got an email saying my password was changed but I did not do it. Someone else may be in our account.
```

## Classification

- Category: `account_access`
- Urgency: `critical`
- Sentiment: `negative`
- Classifier confidence: `high`
- Rationale: The customer says their password was changed but "I did not do it" and that "someone else may be in our account", which points to a possible account takeover with data exposed.

## Summary

A customer writing under the Alder & Pine Architects account (Team plan, 12 seats) says they received an email that their password was changed, that they did not change it, and that someone else may be in the account. This is a suspected account takeover, which the account access guideline says to escalate to security immediately. The takeover is not confirmed: no login or password-change logs were retrieved, and the notification email itself could be a phishing attempt. The requester's identity has not yet been verified.

## Customer context

- Alder & Pine Architects is on the Team plan (annual, 12 seats); the account is active and they have been a customer since 2022-09-05. (`CUST-1006`)
- The email on file is office@alderpine.example; the submission carried no sender email to compare with it. (`CUST-1006`)
- An earlier access ticket opened 2026-07-22 is resolved: the owner was locked out after changing email, identity was verified and access was restored. Nothing in the record links it to this report. (`TKT-2010`)
- The only invoice retrieved is the annual Team plan renewal issued 2026-09-05 for USD 2,280.00, marked paid. (`INV-3008`)

## References

- `SOP-ACCOUNT_ACCESS`: Suspected takeover is a trigger for immediate escalation to security; identity must be verified before discussing the account, and the owner must not be changed on the strength of an email alone.
- `POL-ESCALATION-01`: Security concerns go to the on-call engineer, and each escalation must record who it went to and why.
- `POL-ACCOUNT-01`: Two identity checks are required before restoring access or changing account details.
- `POL-PRIVACY-01`: Account details must not be shared with anyone who has not passed identity verification.
- `POL-SLA-01`: First response for the Team tier is due within 1 business day; the guideline's immediate escalation is a separate requirement.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Escalate the suspected takeover immediately to security and the on-call engineer, and record who it went to and why.** The guideline names security and the escalation policy names the on-call engineer for security concerns, so contacting both covers the two instructions. Escalation does not need to wait for identity verification. Sources: `SOP-ACCOUNT_ACCESS`, `POL-ESCALATION-01`
2. **Verify the requester's identity with two of the permitted checks before discussing the account, restoring access or changing any details. Ask them to state the last invoice amount rather than disclosing it.** Policy requires two checks, and account details cannot be shared with an unverified person. Sources: `POL-ACCOUNT-01`, `POL-PRIVACY-01`, `SOP-ACCOUNT_ACCESS`, `INV-3008`
3. **Prefer the registered phone code and the last invoice amount over the email on file when verifying identity.** If the account or mailbox is compromised, the email on file may not be a safe check. Policy allows any two of the three; this preference is a judgement. Sources: none (agent judgement)
4. **Ask security or the on-call engineer to review recent password changes, logins and email changes on the account, and to decide whether to end sessions or lock it.** No logs were retrieved, so the takeover cannot be confirmed from this evidence, and no retrieved policy covers containment steps. Sources: none (agent judgement)
5. **Send a first reply that acknowledges the report, shares no account details, starts identity verification, and advises the customer not to click links in the password-change email.** A first response is due within 1 business day for the Team tier, and details must stay private until verification. The advice about links is a precaution in case the email was phishing. Sources: `POL-SLA-01`, `POL-PRIVACY-01`, `POL-ACCOUNT-01`

## Confidence

**medium**

- The model rated its own confidence medium: The customer record, guideline and policies were found and support escalation, but the takeover is unconfirmed, the requester is unverified, and the sources name different escalation recipients.

## Flags

None.

## Open questions

- Was the password actually changed, and if so when, for which user and from where? No login or password-change logs were retrieved.
- Was the notification email genuine or a phishing attempt?
- Can the customer still log in, and have they noticed any other unexpected changes?
- Should the escalation go to security, the on-call engineer or both? The guideline and the escalation policy name different recipients.
- Was the email on file changed recently, who is the current owner, and is there a registered phone? The customer record does not show these.
- What is the procedure for containing a compromised account or notifying the customer of a breach? No retrieved policy covers this.

## Review history

None.
