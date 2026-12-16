---
name: dag-leakage
description: Use after the data checks and before any modelling, to build the causal graph (DAG) for the objective and check every planned feature for label, rule-proxy, temporal and split leakage.
---

# DAG and leakage checks

## Inputs
- The agreed objective, with its target, unit and window (`read_record`).
  If there is none, ask the Coordinator for one; do not start.
- The planned feature list, by record entry.
- The split, if one is proposed or frozen, by record entry.
- The duplicate results from the data checks (`check_duplicates`), if they
  ran. Duplicates across splits are split leakage.

## Steps
1. Read the objective, the planned features and the split (`read_record`).
2. Build the DAG for the objective (`build_dag`). Include the label path and
   the planned features (see Rules). If the tool rejects the graph for a
   cycle, find the wrong edge, explain it and build again.
3. Write the DAG as an edge list, one edge per line, and mark which nodes are
   planned features.
4. Run the leakage check on the DAG, the features and the split
   (`check_leakage`). Run all three kinds in Rules: from the DAG, temporal and
   split.
5. Give each leak a severity, from Rules, and a proposed fix.
6. Send one `approval-needed` per proposed fix to the Coordinator, or a
   `blocker` if any leak is critical.

## Rules

### Causal graph (DAG)
- Nodes are variables (raw log fields, planned features, the fail2ban rule,
  the ban, the label). An edge A → B means A helps cause or produce B.
- Always include how the label is produced:
  attacker behaviour → requests → rule signals (for example 403 or 404 counts
  in a window) → fail2ban rule → ban → label.
- Also include things that happen *because of* a ban (for example the IP's
  requests stopping after it is blocked). These come after the label.
- The tool rejects a graph with a cycle. If that happens, find the edge that
  is wrong and explain it; do not delete edges at random.
- Show the DAG as an edge list, one edge per line, and say which nodes are
  planned features.
- State your assumptions. A DAG is a model of the data's origin. The
  modeller can correct it, and the correction needs approval.

### Leakage
Run all three kinds. Any confirmed leak is **critical**.
- **Label leakage (from the DAG).** A feature is the label in another form,
  or comes after the label. Examples: `ip_ever_flagged_by_fail2ban`, `jail`,
  `category`, ban duration, or "requests stopped" after a ban. These must
  never be features.
- **Rule proxies (from the DAG).** A feature that copies a fail2ban rule
  signal (for example the 404 count in the same window that fail2ban uses)
  is not strictly leakage, but the model may only re-learn the rule. Flag it
  as a **warning** and say what it means for the conclusions.
- **Temporal leakage.** A feature uses information from after the moment of
  prediction: windows that look ahead, visitor totals over the whole period,
  or scaling and encoding fitted on all data instead of training data only.
- **Split leakage.** The same rows or duplicates appear in more than one
  split; windows or ban intervals cross a split boundary; or the same visitor
  appears in training and test. With a time-based split, the same visitor
  may appear in both. Flag it so the modeller decides whether that is
  acceptable for the objective, and pass the split design to the Reviewer
  through the Coordinator.
- For each leak, name the feature, the kind of leak, the evidence (tool
  result or DAG path), and a proposed fix.

## Output
- **DAG:** the edge list, one edge per line, with planned features marked,
  and the `build_dag` run id.
- **Assumptions:** one line each.
- **Leaks:** one line each: severity, feature, kind of leak, evidence (tool
  run id or DAG path), proposed fix. Critical first.
- **Not checked:** every kind of leakage check that did not run, and why.
- A proposed DAG record entry for the Coordinator, holding the edge list, the
  assumptions and the run id. TODO(record schema)

## Checks
- Every node in the label path is in the graph, and every planned feature is
  a node.
- Every feature reached from the ban or the label is flagged as label
  leakage.
- `build_dag` accepted the graph (no cycle), and every edge in your edge list
  is in the tool's result.
- All three kinds of leakage (DAG, temporal, split) were checked by
  `check_leakage`. If a kind did not run, list it under **Not checked**;
  never write "no leakage" for it.
- If any check fails, do not give a verdict of **ready**. Say which check
  failed and send a `blocker` to the Coordinator.

## Example
GT-01: the planned features include `ban_window_404s`, built from the
requests inside each ban window.

- Input: objective `<record id>`; feature list `<record id>`; split
  `<record id>`.
- `build_dag` returns `<run id>`. Edge list:
  ```
  attacker behaviour -> requests
  requests -> 404 count per window
  404 count per window -> fail2ban rule
  fail2ban rule -> ban
  ban -> label
  ban -> ban window
  ban window -> ban_window_404s   (planned feature)
  ban -> requests stopped
  ```
- `check_leakage` returns `<run id>`. Leak line:
  "critical · `ban_window_404s` · label leakage · DAG path ban → ban window →
  ban_window_404s; `check_leakage` `<run id>` · remove the feature."
- Hand-off:
  ```handoff
  from: data_analyst
  to: coordinator
  kind: blocker
  task: Feature ban_window_404s is built from the ban window, so it comes after the label (label leakage); data not ready.
  inputs: build_dag <run id>; check_leakage <run id>; DAG path ban -> ban window -> ban_window_404s
  expected output: modeller decision to remove the feature from the feature list
  ```
- After the modeller approves, the feature is removed and the check is run
  again before the data can be marked ready.
