---
kind: pr-curve
description: Precision against recall for each model, with the operating point at the agreed false-alert budget.
---

# Precision–recall curve

## Use when
- Comparing how well models separate attacks from normal traffic when
  attacks are rare.
- Showing where each model operates at the agreed false-alert budget.

## Data
- `make_chart(kind="pr-curve", run_ids=[...], split=..., budget=...)`.
- Scores from each run on the same split. One curve per model; with several
  seeds, a band for the spread across seeds.

## Draw
- x-axis: recall, 0 to 1. y-axis: precision, 0 to 1.
- One line per model; a shaded band if several seeds.
- A marker on each curve at the threshold chosen on validation for the
  agreed false-alert budget.
- A horizontal dashed line at the positive rate of the split: the precision
  of a model that alerts at random.
- PR-AUC and its interval for each model in the legend, from the run.

## Read it as
- Further up and to the right is better; the marker is where the model would
  actually run.

## Mistakes to avoid
- Showing a ROC curve instead, or alone: under heavy imbalance it looks good
  even when precision is poor.
- Choosing the marker on test data. The threshold comes from validation.
- Comparing curves from different splits or label definitions.
- Reading a small gap between curves as a real difference; that needs the
  Reviewer's paired comparison.

## Caveat
- Recall and precision are measured against fail2ban labels.
