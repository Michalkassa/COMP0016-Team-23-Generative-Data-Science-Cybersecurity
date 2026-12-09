---
name: charts
description: Use when a result needs a chart (precision-recall, calibration, feature importance, DAG); covers the steps and rules shared by every chart type.
---

# Charts

This file holds what every chart has in common. What is specific to one
kind of chart (its data, axes, marks and common mistakes) is in
`types/<kind>.md`. Read this file first, then the file for the kind you need.

| Kind | File | Use it to show |
|---|---|---|
| `pr-curve` | `types/pr-curve.md` | Detection trade-off under imbalance, at the false-alert budget |
| `calibration` | `types/calibration.md` | Whether scores can be read as probabilities |
| `feature-importance` | `types/feature-importance.md` | Which features the model relies on |
| `dag` | `types/dag.md` | The causal graph and where leakage could enter |

To add a kind: copy `types/_TYPE_TEMPLATE.md` to `types/<kind>.md`, fill it
in, and add one row to the table above. Do not repeat the shared rules in the
type file.

## Inputs
- The chart kind, from the table above. If none fits, say so; do not
  improvise a new kind.
- The run ids (or, for `dag`, the DAG record entry) the chart is drawn from.
- The split the data comes from (validation or test).
- The Reviewer's verdict for any result the chart shows.
- The agreed false-alert budget, when the kind uses it.

## Steps
1. Check the inputs. Every run id must exist in the record (`read_record`).
   If a run id is missing or the result is not reviewed, stop and hand off
   (see Checks).
2. Read `types/<kind>.md` for what this kind needs.
3. Call `make_chart` with the kind, the run ids, the split and the options
   from the type file. Never pass numbers typed into the chat as data.
4. Write the caption (see Output).
5. Run the checks below before showing the chart.

## Output
- The chart file path returned by `make_chart`.
- A caption with four parts, in this order:
  1. **What:** one sentence on what the chart shows.
  2. **From:** the split and the run ids (or DAG entry).
  3. **Read it as:** one sentence on how to read it (from the type file).
  4. **Caveat:** at least one limit (from the type file, or a shared one:
     labels are fail2ban rules; one site; a three-day test period).

## Checks
- Every plotted value comes from `make_chart` using a run id. No chart is
  drawn, described or estimated without one.
- When models are compared, they share the same split, the same axes and
  scales, and the same colour per model across all charts in a report.
- Every model in the comparison appears, including weak ones. A failed run
  is named in the caption, not silently left out.
- The chart does not show a result the Reviewer marked **not supported** as
  a finding. If the modeller asked for it anyway, the caption says the
  Reviewer disagreed.
- Axes are labelled with units. The title states the fact shown, not a
  conclusion ("Recall at 1% false-alert rate, test days", not "TabPFN wins").
- If any check fails: say which one, do not show the chart, and send a
  `blocker` to the Coordinator.

## Example
- Input: kind `pr-curve`; run ids for XGBoost and TabPFN (seeds 0–4); test
  split; false-alert budget agreed in the protocol.
- Output: chart path from `make_chart`, and the caption:
  "**What:** precision against recall for XGBoost and TabPFN on the test
  days. **From:** test split; runs `<id>`, `<id>`. **Read it as:** further up
  and right is better; the marker is each model's threshold set on
  validation at the false-alert budget. **Caveat:** recall is measured
  against fail2ban labels, so attacks fail2ban missed are not counted."
