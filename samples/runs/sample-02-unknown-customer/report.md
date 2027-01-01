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
- Rationale: The customer reports "exports have been timing out for the last two days" on projects over about 500 tasks, a clear malfunction. Only large exports are affected and nothing suggests lost data or a full work stoppage, so it is medium, though no workaround is mentioned and the "client deadline on Friday" means it should be handled before then.

## Summary

The sender reports that exports have timed out for the last two days on any project with more than about 500 tasks. They need the CSV for a client deadline on Friday, probably 8 January 2027 given the message arrived on Monday 4 January. The sender's email matches no customer record, so their plan tier, response time and ticket history are unknown. The message mentions no data loss or security concern, and the evidence contains no known incident or workaround.

## Customer context

None.

## References

- `SOP-BUG_REPORT`: Steps for confirming, checking, logging and replying to a bug report, and the triggers for escalating it.
- `POL-SLA-01`: First response times by tier, and the rule that an issue stopping an enterprise customer from working is critical.
- `POL-PRIVACY-01`: Limits on sharing account details with a sender who has not passed identity verification.
- `POL-ESCALATION-01`: Checking whether the report meets the conditions for escalation to the on-call engineer.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Identify the customer: reply asking for the email on their account or their customer id, and the workspace name, without sharing any account details until identity is verified.** No record matches the sender's email, and the tier, open tickets and response time all depend on finding the account. Sources: `SOP-BUG_REPORT`, `POL-PRIVACY-01`
2. **In the same reply, ask for the affected project names and approximate task counts, any error text, when the timeouts occur, whether smaller exports work, and the exact time the CSV is needed on Friday.** The guideline calls for confirming what the customer was doing, what they expected and what happened, and engineering needs reproduction steps. Sources: `SOP-BUG_REPORT`
3. **Log the bug with engineering now as export timeouts on projects over about 500 tasks for the last two days, marking the plan tier as unknown and noting the Friday deadline; add the tier and reproduction details when they arrive.** The guideline requires logging the bug, and the symptom is specific enough to start investigating while the account is being identified. Sources: `SOP-BUG_REPORT`
4. **Ask engineering whether there is a known export incident and whether there is a workaround or another way to produce the CSV before Friday.** The evidence shows neither an incident nor a workaround, and the customer's deadline may fall before a fix is ready. Sources: none (agent judgement)
5. **Identify the customer first, then check their open tickets for the same problem, send the ticket reference and the response time for their tier, and raise the urgency to critical if they are an enterprise customer who is blocked from working.** These steps depend on the account and tier, and an enterprise blocker or a third report of the same bug would trigger escalation. Sources: `SOP-BUG_REPORT`, `POL-SLA-01`

## Confidence

**medium**

- The model rated its own confidence medium: The bug guideline and response time policy clearly apply, but no customer record was found, so the tier, ticket history and applicable response time are unknown.
- The customer was looked up and not found.

## Flags

- `customer_not_found`

## Open questions

- Which account and plan tier does the sender belong to?
- Is the customer blocked from working, or only from exporting larger projects?
- Has this customer reported the same problem before?
- Is there a known export incident, and are other customers affected?
- Is there a workaround for exporting projects with more than about 500 tasks?
- What error text appears, and do smaller exports complete normally?
- Does "Friday" mean 8 January 2027, and at what time is the CSV needed?

## Review history

None.
