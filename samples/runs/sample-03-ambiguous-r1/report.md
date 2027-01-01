# Feedback report sample-03-ambiguous-r1

- Status: `pending_review`
- Received: 2026-12-31T10:05:00+00:00 via `chat`
- Customer identifier: `CUST-1003`
- Follow-up of: `sample-03-ambiguous`

## Feedback

```text
Honestly not sure this is worth the money anymore. Things keep going wrong.
```

## Conversation with the customer

**Asked by support-officer:** I'm sorry things keep going wrong. Could you tell me what has been going wrong most recently, and whether you are thinking about cancelling or would like us to fix these problems first?

Customer's reply, recorded 2027-01-01T14:30:48.802899+00:00:

```text
Mostly the exports. They have been timing out on our big projects since November and nobody has answered that ticket. If that gets fixed this month we will stay, otherwise we will cancel.
```

## Classification

- Category: `bug_report` (second candidate: `churn_risk`)
- Urgency: `high`
- Sentiment: `negative`
- Classifier confidence: `low`
- Rationale: Exports "timing out on our big projects since November" with an unanswered ticket is a recurring bug, while "otherwise we will cancel" is an explicit conditional cancellation threat; the two fit about equally, though fixing the bug this month is what the customer says decides whether they stay.

## Summary

Foxglove Studio, a Pro customer, says exports have been timing out on its big projects since November, that nobody has answered the ticket, and that it will cancel unless this is fixed "this month". The evidence for a bug report is the specific recurring fault, which matches open ticket TKT-2006. The evidence for churn risk is the explicit conditional threat to cancel, plus open ticket TKT-2007 asking about data export and the cancellation notice period. Bug report leads because the customer says the fix decides whether they stay, but the churn risk should be handled alongside it.

## Customer context

- Foxglove Studio is an active customer on the Pro plan (monthly, 8 seats), since 2024-06-02. (`CUST-1003`)
- A bug ticket opened 2026-11-27, "Exports time out on large projects", is still open and matches this complaint. (`TKT-2006`)
- A churn-risk ticket opened 2026-12-15 is still open; the customer asked how to export all data and what the cancellation notice period is. (`TKT-2007`)
- Dashboard widgets failed to load for two days (ticket opened 2026-10-04, resolved). (`TKT-2003`)
- Notifications were sent twice (ticket opened 2026-10-21, resolved). (`TKT-2004`)
- The seat count on an invoice did not match the account and was corrected (ticket opened 2026-11-09, resolved). (`TKT-2005`)
- The December 2026 Pro plan invoice for USD 232.00 is paid. (`INV-3004`)

## References

- `SOP-BUG_REPORT`: Using the existing export ticket instead of opening a new one, logging the bug with engineering, and giving the customer the ticket reference and response time.
- `SOP-CHURN_RISK`: Acknowledging the specific problems before any offer, resolving or escalating open issues first, and the service review trigger of three or more tickets in ninety days.
- `POL-SLA-01`: The Pro first response time of 2 business days, against which TKT-2006 should be checked.
- `POL-CHURN-01`: When a retention offer may be made to a Pro customer, and the rules on honouring cancellation and on data export for 30 days afterwards.
- `POL-GOODWILL-01`: The conditions and limit for a possible goodwill credit.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Check TKT-2006 and TKT-2007 for any replies already sent to the customer.** The customer says nobody answered the export ticket, and the retrieved records do not show replies. Pro customers are due a first response within 2 business days, and TKT-2006 has been open since 2026-11-27. Sources: `TKT-2006`, `TKT-2007`, `POL-SLA-01`
2. **Confirm that the export bug is logged with engineering under TKT-2006, including the Pro tier and any reproduction steps, and ask for its status and a realistic fix date.** The guideline calls for using the existing ticket and logging the bug with engineering. The customer's decision to stay depends on the fix, and no engineering status was found. Sources: `SOP-BUG_REPORT`, `TKT-2006`
3. **Reply to the customer acknowledging the export timeouts and the earlier problems, quote TKT-2006 and the Pro response time, and ask which projects are affected and the exact date they need the fix by. Do not open with an offer or promise a fix date engineering has not confirmed.** Both guidelines support a specific acknowledgement and a ticket reference. The message arrived on 2026-12-31, so "this month" read literally ends that day. Sources: `SOP-CHURN_RISK`, `SOP-BUG_REPORT`, `TKT-2006`, `POL-SLA-01`
4. **Answer the questions in TKT-2007: explain how to export all data, state that export remains available for 30 days after cancellation, and confirm the notice period from an authoritative source first.** The ticket is still open, and policy says cancellation requests are honoured without obstruction. The retrieved policies do not state a notice period. Sources: `TKT-2007`, `POL-CHURN-01`
5. **Flag the account for a service review.** Five tickets were opened in the ninety days before this message, above the trigger of three. Sources: `SOP-CHURN_RISK`, `TKT-2003`, `TKT-2004`, `TKT-2005`, `TKT-2006`, `TKT-2007`
6. **If the customer still intends to leave once the open issues have been acknowledged and addressed, consider the retention offer of one month at 50 percent.** Pro customers are eligible, but policy allows the offer only after the open issues have been dealt with. Sources: `POL-CHURN-01`, `SOP-CHURN_RISK`, `CUST-1003`
7. **Consider a goodwill credit of up to one month's plan fee if the company is found at fault and the customer was materially inconvenienced, after checking that none was given in the past six months.** Long-running export failures may meet the policy's conditions, but fault, impact and credit history are not confirmed in the evidence. Sources: `POL-GOODWILL-01`, `TKT-2006`

## Confidence

**low**

- The model rated its own confidence medium: The customer, matching tickets, guidelines and policies were all found, but the lead category is a close call and the missing reply, engineering status and deadline are unconfirmed.
- The classifier could not settle on one category.

## Flags

- `ambiguous_classification`

## Open questions

- Should this lead as a bug report or churn risk? A confirmed fix date the customer accepts would settle it as a bug report; no feasible fix by their deadline, or a firm decision to leave, would make churn risk the lead.
- What exact date does the customer mean by "this month", given that the message arrived on 2026-12-31?
- Did anyone reply to TKT-2006 or TKT-2007? The retrieved records do not show replies or response times.
- What are the cause, engineering status and expected fix date of the export timeouts?
- Which projects are affected, how large are they, and is there a workaround?
- What is the cancellation notice period for a monthly Pro plan? The retrieved policies do not say.
- Has the customer received a goodwill credit in the past six months? None appears in the retrieved records, but they may not list credits.
- Could you share the ticket number or the names of the projects whose exports time out, and the date this month by which you need it working in order to stay?

## Review history

None.
