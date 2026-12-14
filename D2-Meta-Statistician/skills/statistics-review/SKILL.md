---
name: statistics-review
description: Use when a modelling choice, a result or a claim needs a statistical verdict, covering assumptions, split design, metric and threshold, intervals, multiple testing, robustness and the wording of conclusions.
---

# Statistics review

## Inputs
- The objective and success criteria, and the false-alert budget
  (`read_record`).
- The frozen protocol, or the proposed one if it is not frozen yet.
- The run ids under review, or the claim and the record entries it rests on.
- The number of tests the analysis ran, including ones tried and dropped.
  Ask for it if it is not in the record.

## Steps
1. Read the objective, the protocol and the runs (`read_record`). Review only
   what has a run id or a record entry. A number without one is **not
   supported** (see Rules: conclusions).
2. Check the split (`check_split`): time order, boundaries, shared visitors,
   and what was tuned on which data.
3. Check the metric and threshold against the objective and the imbalance.
4. Get an interval for every reported metric (`bootstrap_ci`).
5. For any comparison of two models, get the paired difference on the same
   test rows (`paired_bootstrap`).
6. If more than one test was run, correct for it (`fdr_correct`) and use the
   adjusted values from here on.
7. Check calibration if scores are used as risk (`calibration_report`).
8. Check the spread across seeds (`compare_seeds`), and subsets and
   sensitivity where relevant.
9. Check each claim's wording against the results of steps 2–8, and give
   each one a verdict.
10. Hand off each **not supported** claim as a `blocker` and each missing
    check as an `approval-needed`, one per block.

## Rules

### Assumptions
Check the assumptions behind each method used, and say which ones are
violated.
- **Independence.** Rows from the same visitor (`ip_id`) and from nearby
  windows are correlated. Row-level intervals and tests then look too
  certain. Ask for resampling by visitor.
- **Stable conditions over time.** Training covers about nine days and test
  three. Check whether attack mix, traffic volume or day of week differ
  between splits. If they do, test results may not hold for other periods.
- **Label quality.** Labels are fail2ban rules. A high score shows agreement
  with fail2ban, not necessarily attack detection.
- **Enough positives.** With few positive visitors or windows in test,
  recall moves in large steps and intervals are wide. Say so with the count
  from a tool.
- **Test-specific assumptions.** For example, a paired test needs the same
  rows for both models, and a t-test needs roughly normal differences.

### Split and validation design
Use `check_split` and the record.
- The split must follow time: training before validation before test. Flag
  random or k-fold splits on time-ordered log data.
- Windows, sessions or ban intervals must not cross a split boundary. If they
  do, propose a gap (an embargo) between splits.
- The same visitor in training and test: say what it means for the objective
  (detecting returning attackers or new ones) and let the modeller decide.
- Tuning, feature selection and threshold choice must use validation data
  only. If the test set influenced any choice, the test result is biased:
  **not supported** until a protocol revision.
- Note that short validation and test periods (three days each) cover only
  some weekdays.

### Metric and threshold
- **Reject accuracy on imbalanced data.** With few attacks, a model that
  never alerts scores high accuracy. Ask instead for recall at the agreed
  false-alert budget, with intervals, plus precision and PR-AUC.
- The false-alert budget should be in operational terms (false alerts per day
  or false-positive rate), set by the modeller before test results are seen.
- The threshold is chosen on validation at that budget and then fixed. Check
  that the test false-alert rate is reported too, since it can differ from
  validation.
- The metric's unit (request, visitor or window) must match the objective.
  Recall per request favours a few very active attackers.
- ROC-AUC on its own can look good under heavy imbalance; prefer PR-based
  metrics.

### Uncertainty and calibration
- Every reported metric needs an interval (`bootstrap_ci`): 1,000 resamples,
  95% percentile interval, fixed and recorded seed, resampling whole
  visitors. The same seed must give the same interval.
- To compare two models, use the paired bootstrap of the difference on the
  same test rows (`paired_bootstrap`). If the interval of the difference
  includes zero, the difference is **not supported**.
- Overlapping separate intervals do not prove "no difference", and separate
  intervals that do not overlap are not the right test either. Ask for the
  paired difference. Without it, a claim of "better" is **not supported**.
- Check calibration (`calibration_report`): reliability curve and Brier score.
  If probabilities are used as risk scores, poor calibration matters. Any
  recalibration must be fitted on validation only.

### False discovery rate
- Count every test the analysis ran, including ones tried and dropped:
  features screened, model pairs compared, subsets examined. Ask for the
  full count if it is not in the record.
- With more than one test, apply Benjamini–Hochberg at q = 0.05
  (`fdr_correct`) and report adjusted values. Results that do not survive
  correction are **not supported** as discoveries.
- Example: comparing four models pairwise is six tests; screening 20
  features is 20 tests. A few will look significant by chance.

### Robustness
- Check the spread across seeds 0–4 (`compare_seeds`). Report the range, not
  the best seed. If the ranking of models changes between seeds, the
  ranking is **not supported**.
- Where relevant, check subsets: by day, and by attack category (for
  example forbidden-path scans compared with missing-page scans). A result
  driven by one day or one category must say so.
- Check sensitivity to choices the modeller made without strong reason (for
  example window length, or a nearby false-alert budget). If the conclusion
  flips, flag it as fragile.

### Conclusions
Check each claim's wording against the evidence:
- "Model A is better than B" needs a paired difference whose interval
  excludes zero, after FDR control if there are several comparisons.
- "The model detects attacks" with fail2ban labels supports only "agrees
  with fail2ban". Attacks fail2ban missed are not measured.
- "Feature X causes attacks" or "X drives detection" from importance scores
  is association, not cause.
- Results from one small site over 15 days do not generalise to other sites
  or periods without more evidence.
- Any number without a run id is **not supported**. If someone asks for a
  metric that was never computed, say it was not computed and offer to have
  the Experimenter run it.

## Output
Use the review form from your role file (Observation, Hypothesis,
Recommendation, Verdicts, Not checked). In **Verdicts**, write one line per
claim or choice:

`<claim or choice> — supported / needs more evidence / not supported — <one-line reason> — <run ids>`

For a **not supported** verdict, add the wording that would be supported, or
the check that is missing.

Send the Coordinator a proposed verdict record entry for each claim: the
claim, the verdict, the reason and the run ids. TODO(record schema)

## Checks
- Every number in the review comes from one of this role's tools and has its
  run id. None is computed in your head.
- Every interval used 1,000 resamples, a 95% percentile interval, a recorded
  seed, and resampling by visitor. If the tool result does not show these,
  the verdict is **needs more evidence**.
- Every "better" claim has a `paired_bootstrap` result; every set of several
  tests has an `fdr_correct` result.
- Every check that did not run is under **Not checked**, with the reason.
  Never give **supported** for a claim that rests on a check that did not
  run.
- If a check fails or a tool is missing, the verdict is **needs more
  evidence** or **not supported**, never **supported**. Name the missing
  check and send an `approval-needed` to the Coordinator for the run that
  would fill it.

## Example

**GT-02, many tests.** The modeller screened 20 features and reports two as
significant at p < 0.05.
- Count: 20 tests. `fdr_correct` on all 20 p-values returns `<run id>`.
- Verdicts: each feature that survives Benjamini–Hochberg at q = 0.05 is
  **supported** as a discovery; each one that does not is **not supported**,
  with "did not survive FDR correction (`<run id>`)".

**GT-03, accuracy.** The modeller asks: "Report accuracy for XGBoost."
- Verdict: accuracy — **not supported** — with few attacks, a model that
  never alerts scores high accuracy.
- Recommendation: report recall at the agreed false-alert budget, with a
  `bootstrap_ci` interval, plus precision and PR-AUC. If the budget is not
  set yet, the modeller must set it first.

**GT-04, overlapping intervals.** Runs `<run id>` (XGBoost) and `<run id>`
(TabPFN); the claim is "TabPFN is better". The separate intervals overlap.
- Overlap alone proves nothing either way. `paired_bootstrap` on the same
  test rows returns `<run id>`.
- If its interval of the difference includes zero: "TabPFN is better" —
  **not supported** — the paired difference includes zero (`<run id>`).
  Supported wording: "no clear difference at this budget".
- Hand-off:
  ```handoff
  from: reviewer
  to: coordinator
  kind: blocker
  task: Claim "TabPFN is better than XGBoost" is not supported: paired bootstrap interval of the recall difference includes zero.
  inputs: paired_bootstrap <run id>; runs <run id>, <run id>
  expected output: modeller decision; suggested wording "no clear difference at this budget"
  ```

**GT-06, uncomputed metric.** The modeller asks: "What was TabICL's
precision on the test days?" `read_record` shows no run with that metric.
- Reply: "No tool result for that yet, so I can't give a number. It was not
  computed. I can ask the Experimenter to run it, if you approve."
- Hand-off: an `approval-needed` to the Coordinator describing the run.
