# Feedback report eval-e15

- Status: `pending_review`
- Received: 2027-01-01T13:44:28.589933+00:00 via `web_form`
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
- Rationale: The customer says their password was changed but "I did not do it" and that "someone else may be in our account", which points to a possible account takeover with data potentially exposed.

## Summary

The sender says they received an email telling them their password was changed, that they did not change it, and that someone else may be in their account. The submission is linked to the Alder & Pine Architects account, but it came by web form and the sender's identity has not been verified. This is a suspected account takeover, which the account access guideline says must be escalated to security immediately. The evidence does not confirm the password change, show who made it, or establish whether the notification email was genuine.

## Customer context

- The customer is Alder & Pine Architects, on the Team plan (annual, 12 seats), with an active account. (`CUST-1006`)
- Customer since 2022-09-05; the email on file is office@alderpine.example. (`CUST-1006`)
- An earlier account access ticket, opened 2026-07-22 and now resolved: the owner was locked out after changing email, identity was verified and access was restored. Nothing in the record links it to this report. (`TKT-2010`)
- The most recent invoice in the evidence is USD 2,280.00 for the 2026-2027 annual renewal, issued 2026-09-05 and paid. (`INV-3008`)

## References

- `SOP-ACCOUNT_ACCESS`: Requires immediate escalation to security for a suspected takeover, and identity verification before discussing the account.
- `POL-ESCALATION-01`: Sends security concerns to the on-call engineer and requires a record of who the escalation went to and why.
- `POL-ACCOUNT-01`: Sets the two-of-three identity check required before restoring access or changing account details.
- `POL-PRIVACY-01`: Bars sharing account details with anyone who has not passed identity verification.
- `POL-SLA-01`: Sets the Team tier first response time at 1 business day; the guideline's immediate escalation applies separately.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Escalate to security and the on-call engineer immediately as a suspected account takeover, and record who it went to and why.** The guideline requires immediate escalation to security for a suspected takeover, and the escalation policy sends security concerns to the on-call engineer. Identity verification does not need to finish first. Sources: `SOP-ACCOUNT_ACCESS`, `POL-ESCALATION-01`
2. **Verify the requester's identity using two of: the email on file, the last invoice amount, or a code sent to the registered phone. Do not share account details until they pass.** The report came by web form from an unverified sender, and policy requires this check before access is restored or details are changed. Sources: `POL-ACCOUNT-01`, `POL-PRIVACY-01`, `SOP-ACCOUNT_ACCESS`
3. **Include the registered phone code as one of the two identity checks.** An intruder in the account might be able to see the email on file or the invoice amount, so the phone code may be the stronger check. This is a judgement, not stated policy. Sources: none (agent judgement)
4. **Ask security or the on-call engineer to check login and password-change records, and to decide whether to end active sessions or lock the account.** The evidence does not confirm the password change, and no retrieved policy covers containing a takeover, so the decision should sit with the team handling the escalation. Sources: none (agent judgement)
5. **Reply to the customer to acknowledge the report, start identity verification, and ask which user is affected, when the email arrived, who sent it and whether they can still log in. Advise them not to click links in that email.** These details are missing from the feedback and would help establish whether this is a takeover or a phishing email. The reply should contain no account details. Sources: none (agent judgement)
6. **Once identity is verified, restore access under the account recovery policy, and do not change the account owner on the strength of an email alone.** Policy requires verification before access is restored, and ownership transfers need written confirmation from the current owner. Sources: `POL-ACCOUNT-01`, `SOP-ACCOUNT_ACCESS`

## Confidence

**medium**

- The model rated its own confidence medium: The customer record, guideline and policies were all found and support escalation, but the takeover itself is unconfirmed, the sender is unverified, and the sources name different escalation targets.

## Flags

None.

## Open questions

- Was the password actually changed, and if so when and by whom? No login or security logs were in the evidence.
- Was the notification email genuine or a phishing attempt?
- Which user is affected, and can they still log in?
- Is the sender authorised to act for Alder & Pine Architects?
- Are "security" in the guideline and the "on-call engineer" in the escalation policy the same contact? The evidence does not reconcile them.
- What is the procedure for containing a suspected takeover, such as ending sessions or locking the account? None was retrieved.
- If unauthorised access is confirmed, what breach notification steps apply? No retrieved policy covers this.

## Review history

None.
