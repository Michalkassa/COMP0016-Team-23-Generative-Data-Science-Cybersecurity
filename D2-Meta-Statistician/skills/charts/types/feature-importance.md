---
kind: feature-importance
description: Which features a model relies on, ranked, with spread across seeds.
---

# Feature importance

## Use when
- Explaining what a model relies on.
- Checking whether a model leans on features that copy fail2ban's rules.

## Data
- `make_chart(kind="feature-importance", run_ids=[...], split=..., method=..., top=15)`.
- Importance values from the run, computed by the method named in the record
  (for example permutation importance on validation).

## Draw
- Horizontal bars, features on the y-axis sorted by importance, importance on
  the x-axis.
- Error bars for the spread across seeds.
- Use the feature names from the record; no abbreviations.
- Mark features the Data Analyst flagged as rule proxies.
- State the method and the split in the axis label.

## Read it as
- Longer bars mean the model's performance depends more on that feature.

## Mistakes to avoid
- Causal wording: importance shows what the model uses, not what causes
  attacks.
- Comparing importance values across models computed with different methods.
- Hiding correlated features: when two features carry the same signal,
  importance is split between them, and both can look small.
- Showing only the top features without saying how many there are in total.

## Caveat
- Importance shows association with fail2ban labels, not cause.
