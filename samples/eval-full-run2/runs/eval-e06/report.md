# Feedback report eval-e06

- Status: `pending_review`
- Received: 2027-01-01T13:40:43.333475+00:00 via `web_form`
- Customer identifier: `CUST-1003`

## Feedback

```text
This is the fourth problem in three months. We are evaluating alternatives and will cancel at the end of the month unless things improve.
```

## Classification

- Category: `churn_risk`
- Urgency: `high`
- Sentiment: `negative`
- Classifier confidence: `high`
- Rationale: The customer says they are "evaluating alternatives and will cancel at the end of the month unless things improve", and cites "the fourth problem in three months", so retention should drive handling even though the specific problems are not described.

## Summary

Foxglove Studio, a Pro customer with 8 seats, says this is the fourth problem in three months and that they will cancel at the end of the month unless things improve. They do not name the problems, but their history shows three bug reports and one billing error since 4 October 2026, which fits that count. Two tickets are still open: exports timing out on large projects (TKT-2006), and a question about exporting all data and the cancellation notice period (TKT-2007). The guideline puts acknowledging and resolving these issues ahead of any retention offer.

## Customer context

- Foxglove Studio is an active customer on Pro (monthly, 8 seats), since 2024-06-02. (`CUST-1003`)
- Dashboard widgets failed to load for two days; opened 2026-10-04, resolved. (`TKT-2003`)
- Notifications were sent twice; opened 2026-10-21, resolved. (`TKT-2004`)
- The seat count on an invoice did not match the account and was corrected; opened 2026-11-09, resolved. (`TKT-2005`)
- Exports time out on large projects; opened 2026-11-27, still open. (`TKT-2006`)
- Asked how to export all data and what the cancellation notice period is; opened 2026-12-15, still open. (`TKT-2007`)
- The December 2026 Pro plan invoice for USD 232.00 is paid. (`INV-3004`)

## References

- `SOP-CHURN_RISK`: Order of handling: review tickets, acknowledge specific problems, resolve or escalate open issues, then consider retention. Also the service review trigger of three or more tickets in ninety days.
- `POL-CHURN-01`: When a retention offer may be made, the Pro offer of one month at 50 percent, the rule against obstructing cancellation, and the 30-day export window after cancellation.
- `POL-GOODWILL-01`: Conditions and limits for a possible goodwill credit.
- `POL-SLA-01`: First response target of 2 business days for Pro customers.
- `POL-ESCALATION-01`: Checking whether account manager escalation applies; it covers enterprise and team customers, not Pro.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Reply within 2 business days, acknowledging the dashboard, notification, invoice and export problems specifically, and ask whether the fourth problem is the export fault or something new. Do not open with an offer.** The guideline calls for acknowledging specific problems before any offer, and the customer did not say which problem prompted this message. Sources: `SOP-CHURN_RISK`, `POL-SLA-01`, `TKT-2003`, `TKT-2004`, `TKT-2005`, `TKT-2006`
2. **Chase the open export timeout with the team responsible and get an owner and a target date to share with the customer.** Open issues are to be resolved or escalated first. This fault could also hinder the customer from exporting their data if they leave. Sources: `SOP-CHURN_RISK`, `TKT-2006`, `TKT-2007`
3. **Answer the open question about data export and cancellation: explain how to export, state that export remains available for 30 days after cancellation, and confirm the notice period internally before quoting it.** The question has been open since 2026-12-15, and cancellation must not be obstructed. The notice period is not in the retrieved policies. Sources: `TKT-2007`, `POL-CHURN-01`
4. **Flag the account for a service review.** Five tickets were opened in the ninety days before this message, above the trigger of three. Sources: `SOP-CHURN_RISK`, `TKT-2003`, `TKT-2004`, `TKT-2005`, `TKT-2006`, `TKT-2007`
5. **If the customer still intends to leave once the open issues have been acknowledged and addressed, consider offering one month at 50 percent.** Pro customers are eligible for this offer, but only after their open issues have been dealt with. Sources: `POL-CHURN-01`, `SOP-CHURN_RISK`, `CUST-1003`
6. **Consider whether a goodwill credit of up to one month's plan fee is justified, after checking that none has been given in the last six months.** The policy allows a credit where the company was at fault and the customer was materially inconvenienced. The two-day dashboard failure and the export fault may qualify, but fault and impact need an officer's assessment. Sources: `POL-GOODWILL-01`, `TKT-2003`, `TKT-2006`

## Confidence

**high**

- The model rated its own confidence high: The customer record, churn guideline and retention policy were all found and point the same way, although the customer does not name the fourth problem.

## Flags

None.

## Open questions

- Is the fourth problem the open export timeout (TKT-2006) or something not yet reported?
- What is the cancellation notice period? It is not in the retrieved policies, and it affects the customer's end-of-month deadline.
- Have TKT-2006 and TKT-2007 had any reply, and who owns them? The records do not show this.
- Has the customer received a goodwill credit or retention offer before? None appears in the history, but there is no dedicated field for it.
- What would the customer count as enough improvement to stay?

## Review history

None.
