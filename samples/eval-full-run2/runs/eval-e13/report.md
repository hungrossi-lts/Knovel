# Feedback report eval-e13

- Status: `pending_review`
- Received: 2027-01-01T13:43:44.201126+00:00 via `web_form`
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
- Rationale: The customer says search "does not find text inside attached PDFs" and asks "Is that a bug or just not supported?", so it could be a defect or a missing capability; "Either way we need it" shows a real need but no sign that work is blocked.

## Summary

Foxglove Studio, a Pro customer, reports that search does not find text inside attached PDFs, asks whether that is a bug or simply unsupported, and says they need it either way. Evidence for a feature request: they ask if it is "just not supported" and state a need, without saying it ever worked. Evidence for a bug report: they describe search failing to return content they expected and ask directly if it is a bug. Feature request leads because nothing shows PDF search has worked before, but no retrieved source says whether it is supported, so this must be confirmed before replying definitively.

## Customer context

- Foxglove Studio is an active customer on the Pro monthly plan with 8 seats, since 2024-06-02. (`CUST-1003`)
- Open churn-risk ticket from 2026-12-15: asked how to export all data and what the cancellation notice period is. (`TKT-2007`)
- Open bug ticket from 2026-11-27: exports time out on large projects. (`TKT-2006`)
- The December 2026 Pro plan invoice for USD 232 is paid. (`INV-3004`)

## References

- `SOP-FEATURE_REQUEST`: Steps for restating the request, checking for a match, and adding a vote or logging a new request.
- `SOP-BUG_REPORT`: Steps to follow if PDF search turns out to be supported and is failing.
- `POL-FEATURE-01`: Limits on what the reply may say: no delivery date and no confirmation that the feature will be built.
- `POL-SLA-01`: First response time for Pro customers: 2 business days.

## Suggested actions

Every action below is a proposal. Nothing is done until a human officer approves it.

1. **Ask someone with product knowledge whether search is meant to cover text inside attached PDFs.** The answer decides whether this is handled as a bug or a feature request, and no retrieved source covers it. Sources: none (agent judgement)
2. **Reply within 2 business days of receipt: thank the customer, restate the request, and ask whether PDF search ever worked for them and whether it fails for all PDFs or only some, such as scanned documents. Answer their bug-or-unsupported question only if product has confirmed it, and do not promise a date or that it will be built.** This meets the Pro response time, confirms the request is understood, and gathers the details needed to settle the category. Sources: `SOP-FEATURE_REQUEST`, `SOP-BUG_REPORT`, `POL-SLA-01`, `POL-FEATURE-01`
3. **If PDF search is not supported, search existing feature requests and add the customer's vote to a match, or log a new request with the use case and Pro plan tier.** This is the guideline route for a missing capability; the gatherer could not check existing requests. Sources: `SOP-FEATURE_REQUEST`, `POL-FEATURE-01`, `CUST-1003`
4. **If PDF search is supported, log a bug with engineering, including the Pro tier and any reproduction steps, and give the customer the ticket reference and response time.** This is the guideline route for a defect, and none of the retrieved tickets mentions the same problem. Sources: `SOP-BUG_REPORT`, `POL-SLA-01`, `CUST-1003`
5. **Review the open tickets TKT-2007 and TKT-2006 before replying, and coordinate with whoever is handling them.** The customer recently asked about cancellation and data export and has an unresolved export problem, so another unmet need may matter more than the neutral tone suggests. Sources: `TKT-2007`, `TKT-2006`

## Confidence

**low**

- The model rated its own confidence medium: The customer, guidelines and policies were all found, but nothing retrieved says whether PDF search is supported, so the category remains unsettled.
- The classifier could not settle on one category.

## Flags

- `ambiguous_classification`

## Open questions

- Is searching text inside attached PDFs a supported feature? This would settle whether it is a bug report or a feature request.
- Has search ever found text inside this customer's PDFs, and does it fail for all PDFs or only some, such as scanned documents?
- Does a matching feature request already exist? The gatherer had no tool to check.
- What does the customer need PDF search for? The feedback gives no use case, which is needed to log a new request.
- Is the missing PDF search connected to the cancellation enquiry in TKT-2007? No record links them.
- Has search ever found text inside your attached PDFs before, and does it fail for all PDFs, including ones where you can select and copy the text, or only for some such as scanned documents?

## Review history

None.
