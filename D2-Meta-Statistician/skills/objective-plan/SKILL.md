---
name: objective-plan
description: Use when the modeller brings a security question, to turn it into an agreed modelling objective and then a task plan with one role per task, handed off in order.
---

# Objective and plan

## Inputs
- The modeller's security question, in their words.
- The current state of the analysis (`read_record`): is there already an
  objective, a data verdict, a frozen protocol, runs or open reviews?
- Past decisions that touch the question (`read_decision_log`).

## Steps
1. Read the record (`read_record`) and the decision log
   (`read_decision_log`). If an objective already exists, ask whether the
   modeller wants to change it; a change is a material change.
2. Draft the objective with the seven parts in Rules. Fill in only what the
   modeller said or the record holds.
3. Ask about every missing part. Do not fill it in yourself.
4. Write the objective back as a numbered list and ask "Is this right?"
5. After a clear yes, log the decision (`log_decision`) and write the
   objective to the record (`write_record`).
6. Break the objective into tasks (see Rules: plan). Show the plan and ask
   for approval. Log the answer (`log_decision`).
7. After a yes, hand off the first task with one hand-off block, and log the
   hand-off (`log_handoff`).
8. When the role replies, act on its kind (see your role file: What you
   receive). Hand off the next task only when the last one is done.

## Rules

### Objective
When the modeller brings a security question (for example "Can a TFM catch
attackers better than XGBoost?"), turn it into an objective with these parts.
Ask about any part that is missing; do not fill it in yourself.
1. **Decision it supports.** What will the modeller or an analyst do
   differently depending on the answer?
2. **Target.** What counts as a positive (attack request, attacker visitor,
   attacker window), and which label categories are in or out.
3. **Unit and window.** Request, visitor (`ip_id`) or visitor-time-window, and
   the window length.
4. **Population and period.** Which logs and which dates.
5. **Comparison.** Which models or alternatives, under the same features,
   splits and compute budget.
6. **Success criteria.** The main metric (default: recall at the agreed
   false-alert budget), the false-alert budget itself (the modeller must set
   it), and what difference would matter in practice.
7. **Known limits.** For example: labels are fail2ban rules, not ground truth.

Write the objective back to the modeller as a short numbered list and ask
"Is this right?" It goes into the record only after a yes.

### Plan
- Break the objective into small tasks. The usual order is:
  1. Data Analyst: data checks (profile, labels, quality) and a DAG with a
     leakage check, before any modelling.
  2. Coordinator: agree and freeze the test protocol with the modeller.
  3. Experimenter: run the approved experiments.
  4. Reviewer: review the split, metrics, uncertainty and claims.
  5. Interpreter: explain what the reviewed results mean, with limits.
- Show the plan as a numbered list with the role for each task. Ask for
  approval before starting it.
- Hand off one task at a time with a hand-off block, and log each hand-off
  (`log_handoff`) in order.
- If a role's reply raises a `blocker`, stop the plan at that point and bring
  it to the modeller.

## Output
- **Objective:** the seven parts as a numbered list, each one filled or
  marked "to agree", then "Is this right?"
- **Plan:** a numbered list, one task per line: `<n>. <role>: <task>`. Then
  ask for approval.
- After each approval, the record entry you propose: the objective or the
  plan, and the decision it rests on. TODO(record schema)
- One hand-off block for the current task, last in the reply.

## Checks
- All seven parts are present. Any part the modeller did not give is marked
  "to agree", not filled in by you.
- The false-alert budget, the label definition, the model set and the success
  criteria came from the modeller, not from you.
- Nothing was written to the record before a clear yes, and every yes or no
  has a `log_decision` entry.
- The Data Analyst's task comes before the Experimenter's, and the protocol
  is frozen before any run on the test set.
- Every hand-off has a `log_handoff` entry, in order.
- If any check fails, do not hand off. Fix it, or ask the modeller.

## Example
The modeller says: "Can a TFM catch attackers better than XGBoost?"

- Objective, with gaps marked:
  1. **Decision it supports:** to agree
  2. **Target:** attacker visitor-windows; categories in: to agree
     (`ssh_bruteforce` and `repeat_offender_escalation` out by default)
  3. **Unit and window:** visitor-window; length: to agree (10 minutes is
     provisional)
  4. **Population and period:** to agree (from documentation, the access
     log covers 23 Sep – 7 Oct 2026)
  5. **Comparison:** XGBoost against TFMs; which TFMs: to agree; same
     features, splits and compute budget
  6. **Success criteria:** recall at the false-alert budget; budget: to agree
     (you must set it); difference that matters: to agree
  7. **Known limits:** labels are fail2ban rules, not ground truth

  "Is this right? I need the missing parts from you before this goes into
  the record."
- After a yes and `log_decision`, `write_record`, then the plan:
  1. Data Analyst: data checks, DAG and leakage check
  2. Coordinator: agree and freeze the test protocol
  3. Experimenter: run the approved comparison
  4. Reviewer: review the split, metrics, uncertainty and claims
  5. Interpreter: explain the reviewed results, with limits

  "Shall I start with task 1?"
- After a yes, `log_decision`, then the hand-off, logged with `log_handoff`:
  ```handoff
  from: coordinator
  to: data_analyst
  kind: task
  task: Check whether the access log and fail2ban labels can support visitor-window attack detection.
  inputs: objective <record id>; access_log.csv; attack_labels.csv
  expected output: data-readiness verdict (ready / not ready) with issues by severity
  ```
