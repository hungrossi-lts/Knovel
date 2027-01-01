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

Customer's reply, recorded 2027-01-01T14:18:43.482066+00:00:

```text
Mostly the exports. They have been timing out on our big projects since November and nobody has answered that ticket. If that gets fixed this month we will stay, otherwise we will cancel.
```

## Classification

- Category: `bug_report` (second candidate: `churn_risk`)
- Urgency: `high`
- Sentiment: `negative`
- Classifier confidence: `low`
- Rationale: The customer reports exports "timing out on our big projects since November" with an unanswered ticket, and equally sets a cancellation condition: "If that gets fixed this month we will stay, otherwise we will cancel." The recurring fault and the explicit threat to leave make it high urgency, but it is unclear whether the bug or the retention risk should lead handling.

## Summary

Foxglove Studio, a Pro customer, says exports on its large projects have been timing out since November, that nobody has answered its ticket, and that it will cancel unless this is fixed "this month". Evidence for bug_report: the complaint matches open ticket TKT-2006, and the customer says it will stay if the fault is fixed. Evidence for churn_risk: the customer states a cancellation condition, and open ticket TKT-2007 shows it asked about exporting all its data and the cancellation notice period on 2026-12-15. Bug_report should lead because the fix is what the customer's decision depends on, with the churn-risk steps handled alongside it.

## Customer context

- Foxglove Studio is on the Pro plan (monthly, 8 seats); the account is active and dates from 2024-06-02. (`CUST-1003`)
- A bug report opened 2026-11-27, "Exports time out on large projects", is still open and matches this complaint. (`TKT-2006`)
- A churn-risk ticket opened 2026-12-15 is still open; the customer asked how to export all data and what the cancellation notice period is. (`TKT-2007`)
- A ticket opened 2026-10-04 about dashboard widgets failing to load for two days is resolved. (`TKT-2003`)
- A ticket opened 2026-10-21 about notifications being sent twice is resolved. (`TKT-2004`)
- A ticket opened 2026-11-09 about a wrong seat count on an invoice is resolved; the count was corrected. (`TKT-2005`)
- The December 2026 Pro plan invoice for USD 232.00 is paid. (`INV-3004`)

## References

- `SOP-BUG_REPORT`: Using the existing ticket instead of opening a duplicate, logging the bug with engineering, and giving the customer the ticket reference and response time.
- `SOP-CHURN_RISK`: Acknowledging the specific problems before any offer, resolving or escalating open issues first, and the service review trigger of three or more tickets in ninety days.
- `POL-SLA-01`: The Pro first response time of 2 business days, to check against TKT-2006.
- `POL-CHURN-01`: When a retention offer is allowed, what a Pro customer may be offered, and the rules on cancellation and data export.
- `POL-GOODWILL-01`: Conditions and limit for a possible goodwill credit.
- `POL-ESCALATION-01`: Checking escalation routes: the account manager route covers enterprise and team customers, not Pro, and no data loss, security concern or outage has been reported.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Check TKT-2006 for any reply and confirm whether the export fault has been logged with engineering. If not, log it with the Pro tier and any reproduction steps, and ask engineering for a status and a realistic fix date.** The ticket already covers this fault, so a duplicate is not needed. The customer's decision depends on a fix, and the evidence shows no engineering status. Sources: `TKT-2006`, `SOP-BUG_REPORT`
2. **Reply to the customer acknowledging the export timeouts and the earlier problems, quoting TKT-2006 and the Pro response time. Apologise for the missed response if the ticket confirms there was none, and do not promise a fix date engineering has not given.** The guidelines call for acknowledging specific problems without opening with an offer. TKT-2006 was opened 34 days before this submission, against a Pro first response time of 2 business days. Sources: `TKT-2006`, `SOP-BUG_REPORT`, `SOP-CHURN_RISK`, `POL-SLA-01`
3. **In the same reply, ask for the name or approximate size of a project that times out, and the exact date by which the customer needs the fix.** Project details would help engineering reproduce the fault. The submission is dated 2026-12-31, so "this month" read literally ends that day. Sources: `SOP-BUG_REPORT`, `TKT-2006`
4. **Answer the questions in TKT-2007: how to export all data, and the cancellation notice period once it has been looked up. Include that data export remains available for 30 days after cancellation.** The ticket is still open, and policy says cancellation requests are honoured without obstruction. If the full data export is also affected by the timeouts, the customer needs to know. Sources: `TKT-2007`, `POL-CHURN-01`
5. **Flag the account for a service review.** Five tickets were opened between 2026-10-04 and 2026-12-15, all within ninety days of this submission; the trigger is three or more. Sources: `SOP-CHURN_RISK`, `TKT-2003`, `TKT-2004`, `TKT-2005`, `TKT-2006`, `TKT-2007`
6. **Hold the retention offer of one month at 50 percent until the open issues have been acknowledged and addressed, then consider it if the customer still intends to leave.** Policy allows this offer for Pro customers only after that point. Sources: `POL-CHURN-01`, `SOP-CHURN_RISK`
7. **Consider a goodwill credit of up to one month's plan fee, after confirming that the company was at fault, that the customer was materially inconvenienced, and that no credit was given in the last six months.** A prolonged export fault and an unanswered ticket could meet the policy conditions, but the evidence does not yet confirm them. Sources: `POL-GOODWILL-01`, `TKT-2006`, `INV-3004`

## Confidence

**low**

- The model rated its own confidence medium: The customer, a matching open ticket, and the relevant guidelines and policies were all found, but the lead category is a close call and the ticket's reply history, engineering status and exact deadline are unconfirmed.
- The classifier could not settle on one category.

## Flags

- `ambiguous_classification`

## Open questions

- Which category should lead? A realistic fix date the customer accepts would support bug_report; no near-term fix, or confirmation that the customer is leaving anyway, would support churn_risk.
- Has anyone replied on TKT-2006 or TKT-2007? The evidence does not show replies, so "nobody has answered" is the customer's account.
- What are the cause, engineering status and expected fix date of the export fault?
- What exact date does the customer mean by "this month"? The date of their reply is not shown.
- Which projects time out, how large are they, and is there a workaround?
- What is the cancellation notice period? It is not in the evidence.
- Has the customer received a goodwill credit in the last six months? None appears in the evidence, but those records may not track credits.
- Could you share the ticket number for the export problem and the name or approximate size of a project that times out, and tell us the date by which you need this fixed to stay with us?

## Review history

None.
