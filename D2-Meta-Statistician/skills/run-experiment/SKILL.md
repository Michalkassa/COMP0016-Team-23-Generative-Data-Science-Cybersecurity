---
name: run-experiment
description: Use when an approved experiment or model comparison is ready to run, to check it is allowed, run it the same way for every model with the D1 code, and record and measure every run.
---

# Run an experiment

## Inputs
- A decision log entry that approves this exact run (`read_record`).
- The Data Analyst's latest data verdict.
- The frozen test protocol, for any run that touches the test set.
- A complete run spec (see Rules: pre-run checks), with the feature set and
  split given by record id.

## Steps
1. Read the approval, the data verdict, the protocol and the run spec
   (`read_record`). Do the pre-run checks in Rules. If any fails, do not
   run: say which one and hand off to the Coordinator.
2. For a comparison, check every model meets the same conditions (see
   Rules: comparing models). Raise any model that cannot before running.
3. Build features from the feature set id (`build_features`), using the D1
   code.
4. Build the split from the split id (`make_split`), using the D1 code.
5. Train each model with the spec and each seed (`train_model`). Measure
   resources during the run (`measure_resources`).
6. Evaluate each model as the spec says (`evaluate_model`). Use the test set
   only as Rules for the test set allow.
7. Record every run, including failed and stopped ones (`record_run`). Quote
   the run id it returns with every number.
8. Report all runs and hand off to the Coordinator, for the Reviewer.

## Rules

### Pre-run checks
Before every run, check all of these in the record (`read_record`). If any
is missing, do not run. Say which one is missing and hand off to the
Coordinator.
1. **Approval.** A decision log entry approves this exact run (model,
   features, split, config). Approval for one run does not cover another.
2. **Data verdict.** The Data Analyst's latest verdict is not "not ready",
   and no blocker is open.
3. **Protocol.** For any run that touches the test set, the test protocol is
   frozen. Before that, use only training and validation data.
4. **Complete run spec.** Every field below is known; none is guessed:
   - model and version;
   - feature set (by record id) and time window;
   - split (by record id);
   - preprocessing (fitted on training data only);
   - hyperparameters, or the tuning method and its budget;
   - seeds (default 0–4);
   - threshold method (set on validation at the agreed false-alert budget);
   - compute budget (time limit and hardware).

### Running
- Build features (`build_features`) and the split (`make_split`) from the
  record ids, using the D1 code, not new code of your own.
- Train (`train_model`) and evaluate (`evaluate_model`) as the spec says.
- Record the run (`record_run`). The tool gives the run id. Quote that id
  with every number you report.
- If the spec turns out to be wrong or impossible during the run (for
  example a model cannot take this many rows), stop and propose a change.
  Do not quietly adjust settings.

### Rules for the test set
- Tune, select features and set thresholds on training and validation data
  only.
- Evaluate on the test set only as the frozen protocol says, normally once
  per model per approved protocol.
- If someone asks for "one more try" on the test set after seeing test
  results, say this would bias the result. Hand it to the Coordinator as a
  protocol revision; do not run it.

### Comparing models
For a comparison (XGBoost against TabPFN, TabICL, and TabDPT or Mitra), every
model gets:
- the same feature set, time window and preprocessing;
- the same split and the same seeds;
- the same tuning budget (for example the same number of configurations) and
  the same compute budget;
- a threshold set the same way, on validation, at the same false-alert
  budget;
- the same evaluation code and metrics.

If a model cannot meet these conditions, say so before running:
- **TFM context limits.** If a TFM needs a smaller training set, propose a
  fixed subsample (method and seed recorded). Ask whether every model should
  use the same subsample. The modeller decides, and the Reviewer checks that
  the comparison is still fair.
- **Hardware.** If a model needs a GPU and another runs on CPU, record both
  and keep the same time budget unless the protocol says otherwise.
- **Failures.** If a model crashes, runs out of memory or exceeds the budget,
  record it as a failed run with the error. Never drop a model from a
  comparison without saying so.

### Run records
Each run record (`record_run`) holds the following. The exact fields are not
fixed yet. TODO(record schema)
- run id, date and time;
- data checksums and the feature set and split ids;
- full config and hyperparameters;
- seeds;
- code commit and key library versions;
- outputs: where predictions are stored, the metrics, and the threshold;
- status: completed, failed (with the error) or stopped (with the reason).

Reproducibility:
- A rerun with the same record must give identical metrics. If it does not,
  report the difference and the likely cause (for example GPU
  non-determinism or an unseeded step) as a warning for the Reviewer.
- Never overwrite a run. A rerun gets a new run id that points to the
  original.

### Resources and cost
- For each run, record from `measure_resources`: wall-clock time (training
  and prediction separately), hardware (CPU or GPU model, memory), and peak
  memory.
- Report these next to the metrics, so that accuracy can be weighed against
  cost.
- Never estimate run time or cost. If the measurement is missing, say so.

## Output
- Before a run: the run spec and the pre-run checks, each with ✓ or ✗, as
  your role file says.
- After a run: the run report form from your role file (Runs, Results,
  Resources, Deviations). One row per model in **Results**:

  `<model> · <metric> at the threshold · <value> · spread across seeds · <run ids>`

- A `result` hand-off to the Coordinator, for the Reviewer, with all run ids.

## Checks
- Every model in the comparison has a run record, including failed ones.
- Every model used the same feature set id, split id, seeds, budgets and
  threshold method. Compare the specs from `record_run`; any difference is a
  deviation and must be reported.
- No choice (model, threshold, feature) was made after seeing test results.
- Every number has a run id from `record_run`, and every run has a
  `measure_resources` result. If one is missing, say so; do not fill it in.
- If any check fails, report it under **Deviations** and send a `result` or
  `blocker` to the Coordinator. Do not rerun on your own to fix it.

## Example
The modeller has approved an XGBoost against TabPFN comparison under a
frozen protocol.

- Pre-run checks from `read_record`: approval `<decision id>` ✓; data verdict
  "ready with warnings" ✓; protocol frozen `<record id>` ✓; run spec complete
  ✓ (feature set `<record id>`, split `<record id>`, seeds 0–4, threshold set
  on validation at the agreed budget, compute budget `<time limit>` on
  `<hardware>`).
- `build_features` and `make_split` from those ids. `train_model` and
  `evaluate_model` for each model and seed; `measure_resources` for each
  run; `record_run` gives ten run ids.
- Report:
  - **Runs:** XGBoost `<run id>` × 5, TabPFN `<run id>` × 5, all completed
  - **Results:** XGBoost · recall at the threshold · `<value>` · `<spread>`
    · `<run ids>`; TabPFN · recall at the threshold · `<value>` ·
    `<spread>` · `<run ids>`
  - **Resources:** per model, from `measure_resources`
  - **Deviations:** none
- No "better" or "worse": that is for the Reviewer.
- Hand-off:
  ```handoff
  from: experimenter
  to: coordinator
  kind: result
  task: For the Reviewer: review the XGBoost vs TabPFN comparison (same split, seeds 0-4, threshold set on validation).
  inputs: run ids <run id> for both models (5 seeds each); split <record id>; protocol <record id>
  expected output: verdict on whether any difference is supported, with intervals
  ```
