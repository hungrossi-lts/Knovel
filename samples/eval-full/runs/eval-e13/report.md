# Feedback report eval-e13

- Status: `pending_review`
- Received: 2027-01-01T10:43:14.010064+00:00 via `web_form`
- Customer identifier: `CUST-1003`

## Feedback

```text
Search does not find text inside attached PDFs. Is that a bug or just not supported? Either way we need it.
```

## Classification

- Category: `feature_request` (second candidate: `bug_report`)
- Urgency: `medium`
- Sentiment: `neutral`
- Classifier confidence: `low`
- Rationale: The customer says search "does not find text inside attached PDFs" and asks "is that a bug or just not supported?", so it fits a bug report and a feature request about equally; "Either way we need it" shows a real need but not blocked work.

## Summary

Foxglove Studio, a Pro customer, reports that search does not find text inside attached PDFs, asks whether this is a bug or simply not supported, and says they need it either way. The case for a feature request is that they ask whether it is "just not supported" and do not say it ever worked; the case for a bug report is that they describe search failing to return text and ask whether it is a bug. Feature request leads for now because nothing in the message or the ticket history indicates that PDF search worked before, but the evidence does not say whether it is supported. The customer also has an open ticket from 2026-12-15 asking about data export and the cancellation notice period, which the officer should know before replying.

## Customer context

- Foxglove Studio is on the Pro plan (monthly, 8 seats), with an active account, and has been a customer since 2024-06-02. (`CUST-1003`)
- Open churn_risk ticket from 2026-12-15: asked how to export all data and what the cancellation notice period is. (`TKT-2007`)
- Open bug report from 2026-11-27: exports time out on large projects. (`TKT-2006`)

## References

- `SOP-FEATURE_REQUEST`: Steps for handling this as a feature request: restate the request, check for a match, add a vote or log it, and promise no date.
- `SOP-BUG_REPORT`: Steps to follow instead if PDF search turns out to be supported and is failing.
- `POL-FEATURE-01`: Limits on what the reply may say: no delivery date and no confirmation that the feature will be built.
- `POL-SLA-01`: First response time for a Pro customer: 2 business days.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Ask product or engineering whether search is meant to cover text inside attached PDFs.** This answers the customer's direct question and decides whether the feature request or bug report steps apply; nothing in the evidence settles it. Sources: none (agent judgement)
2. **Reply within 2 business days, thanking the customer, restating the request, and asking whether PDF text search ever worked for them and, if so, when it stopped. Do not promise a date or say the feature will be built.** The Pro first response time is 2 business days, the guideline calls for confirming the request, and policy bars commitments on delivery. Sources: `SOP-FEATURE_REQUEST`, `POL-FEATURE-01`, `POL-SLA-01`
3. **If PDF search is not supported, search existing feature requests and add the customer's vote to a match, or log a new request with the use case and Pro tier.** This is the guideline's route for feature requests, and the customer may be told whether a request exists and that their vote was added. Sources: `SOP-FEATURE_REQUEST`, `POL-FEATURE-01`
4. **If PDF search is supported, log a bug with engineering, including the Pro tier and reproduction steps, and give the customer the ticket reference and response time.** This is the guideline's route for bugs, and none of the customer's open tickets covers the same problem. Sources: `SOP-BUG_REPORT`, `TKT-2006`, `TKT-2007`
5. **Review the status of the two open tickets, TKT-2007 and TKT-2006, before replying.** The customer recently asked about cancellation and has an unresolved export problem, so an unmet need now may matter more than the neutral wording suggests. The feedback itself does not mention leaving. Sources: `TKT-2007`, `TKT-2006`

## Confidence

**low**

- The model rated its own confidence medium: The customer, guidelines and policies were all found, but nothing retrieved shows whether PDF text search is supported, so the category remains uncertain.
- The classifier could not settle on one category.

## Flags

- `ambiguous_classification`

## Open questions

- Is searching text inside attached PDFs a supported feature? If it is, this should be handled as a bug report; if not, as a feature request.
- Has PDF text search ever worked for this customer, and if so, when did it stop?
- Does a matching feature request already exist? This could not be checked with the tools available.
- What is the customer's use case for PDF search, and how much does the gap affect their work?
- Have the cancellation and data export questions in TKT-2007 been answered?
- Has searching for text inside attached PDFs ever worked for you before, and if so, when did it stop?

## Review history

None.
