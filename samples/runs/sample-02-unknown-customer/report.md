# Feedback report sample-02-unknown-customer

- Status: `pending_review`
- Received: 2026-12-31T09:20:00+00:00 via `web_form`
- Customer identifier: `j.okafor@harbourline.example`

## Feedback

```text
Exports have been timing out for the last two days on any project with more than about 500 tasks. We have a client deadline on Friday and need the CSV.
```

## Classification

- Category: `bug_report`
- Urgency: `high` (classifier said `medium`; raised: Raised from medium because the Friday deadline may be the day after the message was received, and the Team (1 business day) and Pro (2 business days) first response times in POL-SLA-01 may not meet it. It is not set to critical because nothing confirms an enterprise customer who is blocked from working.)
- Sentiment: `negative`
- Classifier confidence: `high`
- Rationale: "Exports have been timing out for the last two days" on projects with "more than about 500 tasks" describes a specific malfunction; it is limited to large exports rather than stopping all work, but the "client deadline on Friday" makes it time-sensitive, so an officer should aim to resolve it or offer another way to get the CSV before then.

## Summary

A customer reports that exports have been timing out for two days on any project with more than about 500 tasks. They need a CSV for a client deadline on Friday; the message arrived on Thursday 31 December 2026, so this may mean the next day, 1 January 2027. No customer record matches the email address supplied, so plan tier, ticket history and the applicable response time are unknown. The message gives no project name or error text, and mentions no data loss or security concern.

## Customer context

None.

## References

- `SOP-BUG_REPORT`: Steps for confirming, checking for duplicates, logging and replying to a bug report, and the escalation triggers to check once the customer is identified.
- `POL-SLA-01`: First response times by tier, and the rule that an issue stopping an enterprise customer from working is critical.
- `POL-ESCALATION-01`: Checking whether on-call escalation applies; it covers data loss, security concerns and outages, none of which is confirmed.
- `POL-PRIVACY-01`: Limits on sharing account details before identity verification, relevant if staff consider supplying the CSV themselves.
- `POL-ACCOUNT-01`: The identity checks available if verification is needed: two of email on file, last invoice amount, or a code sent to the registered phone.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Identify the customer: reply to the submission address asking for their account email or customer id, without sharing any account details.** No record matches the address supplied, and tier, ticket history and response time all depend on knowing the account. Sources: `POL-SLA-01`, `POL-PRIVACY-01`
2. **In the same reply, ask for the affected project name, any error text, whether smaller exports work, and the exact date and time of the deadline.** The guideline calls for confirming what the customer was doing, what they expected and what happened; the deadline date determines how quickly help is needed. Sources: `SOP-BUG_REPORT`
3. **Log the bug with engineering now, marking the tier as unknown, with the details reported so far: exports time out on projects above about 500 tasks, for two days.** The guideline requires logging with engineering. Logging before the customer is identified is a suggestion based on the short deadline, and the ticket can be updated or merged once the tier and any existing ticket are known. Sources: `SOP-BUG_REPORT`
4. **Ask engineering whether there is a known export problem and whether there is another way to produce a CSV for a large project before the deadline.** The evidence contains no workaround and no incident status, and the customer's immediate need is the file. Sources: none (agent judgement)
5. **Identify the customer first, then check their open and past tickets for the same problem, and treat the case as critical if they are an enterprise customer blocked from working.** An existing ticket should be found before a duplicate is kept open, and a blocked enterprise customer or a third report of the same bug is an escalation trigger. Sources: `SOP-BUG_REPORT`, `POL-SLA-01`
6. **Identify the customer first, then give them the ticket reference and the response time for their tier.** The guideline requires both, and no response time can be promised until the tier is known. Sources: `SOP-BUG_REPORT`, `POL-SLA-01`

## Confidence

**medium**

- The model rated its own confidence medium: The bug guideline and relevant policies were found and fit the report, but the customer was not identified, so tier, history and the applicable response time are unconfirmed.
- The customer was looked up and not found.

## Flags

- `customer_not_found`

## Open questions

- Which account does this customer belong to, and what is its plan tier?
- Does "Friday" mean 1 January 2027, and at what time is the CSV needed?
- Is there already an open ticket, or have there been earlier reports of this problem from the same customer?
- Which projects are affected, what error appears, and do exports of smaller projects work?
- Is this a known or wider export problem? Incident status was not checked because the gatherer's tools do not cover it.
- Is there a workaround for exporting large projects? The retrieved evidence does not contain one.

## Review history

None.
