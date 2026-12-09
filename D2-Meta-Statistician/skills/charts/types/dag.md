---
kind: dag
description: The causal graph built by the Data Analyst, with features and leakage paths highlighted.
---

# Causal graph (DAG)

## Use when
- Explaining how the labels are produced and why a feature was removed as
  leakage.
- Showing which planned features are rule proxies.

## Data
- `make_chart(kind="dag", dag_entry=...)`.
- The DAG record entry from `build_dag`, and the leakage check results from
  `check_leakage`. This kind takes a record entry instead of run ids.

## Draw
- Left to right in time order: attacker behaviour, requests, rule signals,
  fail2ban rule, ban, label, then anything that happens after the ban.
- Different node styles for raw fields, planned features, the label, and
  variables that come after the label.
- Leakage paths in a warning colour, labelled with the kind of leak.
- Removed features shown crossed out, with the decision log entry that
  removed them.

## Read it as
- An arrow means "helps cause or produce"; a feature reached from the label
  is leakage.

## Mistakes to avoid
- Drawing edges that are not in the record's DAG.
- Presenting the DAG as proven. It is the team's agreed assumption about how
  the data was produced.

## Caveat
- The DAG shows assumptions agreed with the modeller, not facts tested from
  the data.
