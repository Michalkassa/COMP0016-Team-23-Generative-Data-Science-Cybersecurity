---
kind: calibration
description: Reliability curve showing whether each model's scores match the observed attack rate.
---

# Calibration (reliability) curve

## Use when
- Scores will be read as probabilities or risk levels (for example "90% likely
  to be an attacker").
- Comparing calibration between XGBoost and the TFMs.

## Data
- `make_chart(kind="calibration", run_ids=[...], split=..., bins=10)`.
- Scores and labels from each run on the same split; the Brier score from the
  run.

## Draw
- x-axis: mean predicted score in each bin, 0 to 1. y-axis: observed share of
  positives in each bin, 0 to 1.
- A diagonal reference line: perfect calibration.
- One line per model, with points sized or labelled by the number of rows in
  each bin.
- A small histogram of scores under the main plot, because with rare attacks
  most rows fall in the lowest bins.
- Brier score per model in the legend, from the run.

## Read it as
- Closer to the diagonal means scores can be trusted as probabilities.

## Mistakes to avoid
- Equal-width bins where most bins are almost empty: say how many rows each
  bin has, or use bins with equal counts.
- Recalibrating on test data. Any recalibration is fitted on validation.
- Treating good calibration as good detection; they are separate questions.

## Caveat
- With few positives, the high-score bins rest on very few rows.
