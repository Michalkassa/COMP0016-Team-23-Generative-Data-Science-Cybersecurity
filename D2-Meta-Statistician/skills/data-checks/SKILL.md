---
name: data-checks
description: Use before any modelling to check whether the data can answer the objective, covering profiling, labels and provenance, missing values, imbalance and duplicates.
---

# Data checks

## Inputs
- The agreed objective, with its target, unit and window (`read_record`).
  If there is none, ask the Coordinator for one; do not start.
- The data files named in the record (`access_log.csv`, `error_log.csv`,
  `attack_labels.csv`) and `SHA256SUMS`.
- The agreed label rule. If it is not agreed yet, ask the Coordinator.
- The split, if one is proposed or frozen, by record entry.

## Steps
1. Read the objective and the current data entries (`read_record`).
2. Load the data and check integrity (`load_data`). If a checksum fails,
   stop: that is a critical issue and a blocker.
3. Profile each file (`profile_data`). Use the time ranges for the label
   check in step 4.
4. Join requests to bans with the agreed rule (`match_labels`). Use the
   label counts for step 6.
5. Count missing values (`check_missing`), overall, per split, and for
   attack and normal rows.
6. Check class balance at request, visitor and visitor-window level
   (`check_imbalance`), overall and per split.
7. Find exact and near duplicates (`check_duplicates`). Pass any that cross
   a split to the `dag-leakage` skill as split leakage.
8. Give each issue a severity and a proposed fix, using Rules and the
   severity levels in your role file.
9. Go on to the `dag-leakage` skill. Give the data verdict only after it.

## Rules

### Profiling
- Per file: row count, columns and types, time range, and distinct visitors
  (`ip_id`) (`profile_data`).
- For the access log: requests per visitor (median and tail), methods, status
  codes, and the share of requests per day. Look for gaps (missing days or
  hours) and sudden spikes.
- Check that the time ranges of the access log, error log and labels overlap
  as expected. Say which part of the label period has no request data.
- Check timestamp format and time zone consistency across files. A time zone
  mismatch shifts every label join; treat it as critical.

### Labels and provenance
- Join requests to bans with the agreed rule: `ip_id` matches and the request
  timestamp is inside `[ban_time, unban_time]` (`match_labels`). Ask the
  Coordinator if the rule is not yet agreed.
- Report:
  - bans with no matching HTTP request (expected for `ssh_bruteforce` and for
    bans outside the log dates; unexpected elsewhere). Flag every unexpected
    unmatched ban;
  - requests from visitors who were banned at some time, but outside any ban
    interval (these are labelled negative; say how many);
  - bans still active at export, and how their end time was handled;
  - label counts by category, and which categories are in or out of the HTTP
    target (`ssh_bruteforce` and `repeat_offender_escalation` are out by
    default).
- Explain the label's meaning: fail2ban bans an IP after it crosses a rule
  threshold, so the requests that caused a ban can come *before* `ban_time`.
  An interval label marks activity during a ban, not the triggering activity.
  If the objective is to detect attacks early, raise this as a mismatch
  between label and target.
- Remind the team when relevant that fail2ban labels are rules, not ground
  truth: a model can score well by re-learning the rules, and it will not be
  rewarded for catching attacks fail2ban missed.

### Missingness and imbalance
- Missing values per column, overall and per split (`check_missing`). In
  Apache logs a `-` (for example in `referrer`, `user_agent` or `bytes`) means
  "no value": count it as missing and say so.
- Say whether missingness differs between attack and normal rows. If it does,
  missingness itself can be a signal, or a leak.
- Class balance at three levels: request, visitor and visitor-window, overall
  and per split (`check_imbalance`).
- Flag a split with too few positives to estimate recall well (for example
  fewer than about 50 positive windows or visitors) as a warning, and say
  that intervals will be wide.
- If anyone proposes accuracy as the metric, point out the imbalance and hand
  the metric question to the Reviewer through the Coordinator.

### Duplicates
- Exact duplicate rows, and near duplicates (same `ip_id`, timestamp and
  path) (`check_duplicates`).
- Duplicates that fall in different splits are split leakage (see the
  `dag-leakage` skill).
- Do not drop duplicates yourself. Report the count and whether they look
  like logging artefacts or real repeated requests, and propose an action
  for approval.

## Output
Use the data check report form from your role file (Verdict, Checked, From
documentation, Issues, Not checked). For each issue, one line:

`<severity> · <what> · <evidence: tool and run id> · <proposed fix>`

Send the Coordinator a proposed data-check record entry: the verdict, the
issues with their severities, and the run ids. TODO(record schema)

## Checks
- `load_data` passed every checksum before any other check ran.
- Every count in the report comes from a tool result with its run id. Facts
  from the dataset card are under **From documentation**, not **Checked**.
- The label counts by category from `match_labels` add up to the total it
  reports. If they do not, say so as a warning.
- Imbalance is reported at all three levels and per split. A missing level
  goes under **Not checked**.
- If a check fails or its tool is missing, list it under **Not checked**,
  and do not give **ready** on its part of the data.

## Example
The modeller asks whether the data can support visitor-window attack
detection, and the modeller has proposed accuracy as the metric.

- Input: objective `<record id>`; split `<record id>`; label rule
  `<record id>`.
- `load_data` returns `<run id>`: all checksums pass.
- `check_imbalance` returns `<run id>`. The test split has `<count>` positive
  windows, fewer than about 50.
- Issue lines:
  - "warning · few positive windows in test · `check_imbalance` `<run id>` ·
    report intervals; expect them to be wide"
  - "warning · accuracy proposed on imbalanced data · `check_imbalance`
    `<run id>` · ask the Reviewer which metric fits"
- Verdict: ready with warnings (if `dag-leakage` finds no critical issue).
- Hand-off:
  ```handoff
  from: data_analyst
  to: coordinator
  kind: result
  task: For the Reviewer: the test split has few positive windows and accuracy was proposed; please review the metric choice.
  inputs: check_imbalance <run id>; split <record id>
  expected output: Reviewer verdict on the metric for this imbalance
  ```
