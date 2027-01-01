# Feedback report sample-02-unknown-customer

- Status: `pending_review`
- Received: 2027-01-04T09:20:00+00:00 via `web_form`
- Customer identifier: `j.okafor@harbourline.example`

## Feedback

```text
Exports have been timing out for the last two days on any project with more than about 500 tasks. We have a client deadline on Friday and need the CSV.
```

## Classification

- Category: `bug_report`
- Urgency: `medium`
- Sentiment: `negative`
- Classifier confidence: `high`
- Rationale: "Exports have been timing out for the last two days on any project with more than about 500 tasks" describes a reproducible product fault. It affects one function rather than all work, so it is medium, but no workaround is mentioned and the "client deadline on Friday" makes it time-sensitive within that level.

## Summary

A customer writing from j.okafor@harbourline.example reports that CSV exports have timed out for the last two days on any project with more than about 500 tasks. They need the CSV for a client deadline on Friday, most likely 8 January 2027, and mention no workaround. The email matches no customer record, so their plan tier, open tickets and any earlier reports of this fault are unknown. The message does not mention data loss, a security concern or an intention to cancel.

## Customer context

None.

## References

- `SOP-BUG_REPORT`: Steps for confirming, checking, logging and replying to a bug report, and the triggers for escalating it.
- `POL-SLA-01`: First response times by plan tier, and the rule that an issue stopping an enterprise customer from working is critical.
- `POL-ESCALATION-01`: Checking whether the report meets the threshold for the on-call engineer; nothing in the message shows data loss, a security concern or an outage.
- `POL-PRIVACY-01`: Limit on sharing account details before the sender has passed identity verification.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Identify the customer: reply to the sender asking for the account email or customer id and the plan tier, without sharing any account details until identity is verified.** No record matches the email, and the response time, ticket check and enterprise trigger all depend on knowing the account. Sources: `SOP-BUG_REPORT`, `POL-SLA-01`, `POL-PRIVACY-01`
2. **In the same reply, ask for the affected project names and task counts, any error text, when the timeouts began, and the exact deadline.** The guideline calls for confirming what the customer was doing, what they expected and what happened, and engineering needs reproduction steps. Sources: `SOP-BUG_REPORT`
3. **Identify the customer, then check their open tickets for the same export problem and confirm whether an escalation trigger applies.** The guideline requires this check before a new ticket is opened. An enterprise customer blocked from working would make this critical, and a third report of the same bug is an escalation trigger. Sources: `SOP-BUG_REPORT`, `POL-SLA-01`
4. **Identify the customer, then log the bug with engineering if no ticket exists, including plan tier, the threshold of about 500 tasks, the two-day duration and the Friday deadline.** The guideline requires plan tier and reproduction steps in the log. If the customer is slow to reply, the officer could consider logging it with the tier marked unknown, given the deadline. Sources: `SOP-BUG_REPORT`
5. **Identify the customer, then send them the ticket reference and the first response time for their tier.** The guideline requires both, and the response time cannot be stated until the tier is known. Sources: `SOP-BUG_REPORT`, `POL-SLA-01`
6. **Ask engineering whether this is a known or wider fault, and whether there is another way to produce the CSV before Friday.** The evidence contains no known-issue notice or workaround, and the customer's immediate need is the file itself. Sources: none (agent judgement)

## Confidence

**medium**

- The model rated its own confidence medium: The bug guideline and response-time policy clearly cover this report, but the customer was not found, so tier, ticket history and two escalation triggers could not be checked.
- The customer was looked up and not found.

## Flags

- `customer_not_found`

## Open questions

- Which account does the sender belong to, and what is its plan tier?
- Is this an enterprise customer who is blocked from working, which would make the issue critical?
- Has this customer reported the same export problem before, or is there already an open ticket?
- Which projects are affected, how many tasks do they have, and what error text appears?
- Is the deadline Friday 8 January 2027, and at what time?
- Is this a known fault or part of a wider outage? The evidence does not cover engineering or system status.
- Is there a workaround for exporting large projects? None appears in the evidence.

## Review history

None.
