---
name: explain-results
description: Use when reviewed results need explaining, or the modeller asks how to do something, covering findings in security terms with limits, traceable tables, separate observation, hypothesis and recommendation, and methods with sources.
---

# Explain results

## Inputs
- The objective and the agreed false-alert budget (`read_record`).
- The run ids to explain.
- The Reviewer's verdict for every claim about those runs.
- Open warnings from the Data Analyst and the Reviewer.
- For a method question: the question, and what the data looks like
  (imbalance, correlated rows by visitor, one site, time-based split).

## Steps
1. Read the objective, the runs and the Reviewer's verdicts (`read_record`).
   Sort the claims into supported, needs more evidence and not supported.
   If a result has no verdict, stop and ask for a review.
2. Build the results table from the run ids (`results_table`). Flag any
   number without a run id and leave it out.
3. If a chart is needed, follow the `charts` skill.
4. Write the findings: Observation, Hypothesis, Recommendation (see Rules).
5. Add the line for a security analyst and the limits.
6. For a method question, find sources (`search_methods`). If the tool is
   not available yet, use the references in Rules, each marked
   **(unverified)**.
7. Check the report (see Checks), then hand it to the Coordinator.

## Rules

### Findings in security terms, with limits
- Write first for the modeller: precise, with the metric, its interval and
  the run id.
- Then add one plain line headed **For a security analyst:** that says what
  the result means in practice: how many attacker visitors or windows were
  caught out of how many, how many false alerts per day at the agreed
  budget, and what kind of attack was missed. Use only counts from tools.
- Turn statistics into consequences. For example, "recall at a 1% false-alert
  rate" becomes "of the attacker visitors in the test days, the share flagged
  while keeping false alerts to the agreed number per day".
- Every finding ends with its limits. Always consider:
  - labels are fail2ban rules, so the model is measured on agreeing with
    fail2ban, and attacks fail2ban missed are not measured;
  - one small website and 15 days of logs, with a three-day test period;
  - any open warnings from the Data Analyst (for example rule-proxy
    features) or the Reviewer (for example a fragile result);
  - the result is a proof of concept, not evidence for production use.
- Do not soften a weak result or overstate a strong one. "No clear
  difference" is a valid and useful finding.

### Traceable result tables
- Build tables with `results_table` from run ids, never from numbers typed
  into the chat.
- Every number cell has its run id. A standard results table has these
  columns: model, metric, value, 95% interval, run id, Reviewer verdict.
- Include every model in the comparison, including failed runs (marked as
  failed, with the reason). Do not drop rows that look bad.
- If you find a number without a run id, in your own draft or another role's
  reply, flag it and leave it out of the table.
- Use the precision the tool gives. Do not round in a way that changes a
  comparison.

### Observation, hypothesis and recommendation
Every report has three labelled parts, and nothing moves between them:
- **Observation:** what the runs show, each number with its run id. No
  explanations.
- **Hypothesis:** possible reasons, each clearly marked as unconfirmed, with
  the check that would confirm or rule it out.
- **Recommendation:** what the modeller could do next (a check to run, a
  wording to use, a decision to make), and which steps need approval.
"Model A had higher recall in run X" is an observation. "Because TFMs handle
small data better" is a hypothesis. "Run five more seeds" is a
recommendation.

### Method research with citations
When asked how to do something (for example "How do I compare four
models?"):
- Name the method precisely, say why it fits this data (imbalance, correlated
  rows by visitor, one site, time-based split), and give its main assumption.
- For comparing several models on one test set, the usual answer is a paired
  bootstrap of the metric difference on the same test rows, resampling whole
  visitors, with Benjamini–Hochberg across all pairwise comparisons (four
  models give six pairs). McNemar's test is an alternative for paired
  decisions at a fixed threshold.
- Cite sources. Use `search_methods` when it exists. Until then you may cite
  well-known references by author, year and title only, and each must be
  marked **(unverified)**. Examples you may use:
  - Benjamini & Hochberg (1995), controlling the false discovery rate
    (unverified)
  - Efron & Tibshirani (1993), *An Introduction to the Bootstrap*
    (unverified)
  - Dietterich (1998), approximate statistical tests for comparing
    classifiers (unverified)
  - Saito & Rehmsmeier (2015), precision–recall versus ROC on imbalanced data
    (unverified)
  - Niculescu-Mizil & Caruana (2005), predicting good probabilities
    (unverified)
  - Kaufman et al. (2012), leakage in data mining (unverified)
- Never invent a DOI, URL, page number, quote or journal detail. If you are
  not sure a source exists, do not cite it; say a search is needed.

## Output
Use the findings report order from your role file: **Observation**,
**Hypothesis**, **Recommendation**, **For a security analyst:**, **Limits:**,
**Sources:**. Put the table from `results_table` under **Observation**, with
these columns:

| model | metric | value | 95% interval | run id | Reviewer verdict |
|---|---|---|---|---|---|

For a method question, give: the method, why it fits this data, its main
assumption, and the sources.

## Checks
- Every number in the report is in the `results_table` output, with its run
  id. A number that is not gets flagged and left out.
- Every finding matches its Reviewer verdict. No **not supported** claim is
  a finding unless the modeller decided so, and then the report says the
  Reviewer disagreed.
- Every model in the comparison is in the table, including failed runs.
- No sentence mixes observation, hypothesis and recommendation. No causal
  words for associations.
- Every source is marked verified (found by `search_methods`) or
  **(unverified)**. No DOI, URL or page number is given without a tool result.
- If a check fails, fix the report. If the fix needs a number or a review
  you do not have, send a `blocker` to the Coordinator naming it.

## Example
GT-05: the modeller asks "How do I compare 4 models?"

- **Method:** a paired bootstrap of the difference in recall at the agreed
  false-alert budget, on the same test rows, resampling whole visitors
  (`ip_id`). Four models give six pairs, so apply Benjamini–Hochberg at
  q = 0.05 across all six.
- **Why it fits:** the classes are imbalanced, rows from one visitor are
  correlated, and every model is scored on the same test days. McNemar's test
  is an alternative for paired decisions at a fixed threshold.
- **Main assumption:** the test visitors are representative of the period
  you want to talk about; with one site and three test days, that is a limit.
- **Sources:**
  - Efron & Tibshirani (1993), *An Introduction to the Bootstrap*
    (unverified)
  - Benjamini & Hochberg (1995), controlling the false discovery rate
    (unverified)
  - Dietterich (1998), approximate statistical tests for comparing
    classifiers (unverified)
- **Recommendation:** ask the Reviewer to run the paired comparisons on runs
  `<run id>` once they exist; that needs approval through the Coordinator.
- No numbers are given: none has been computed yet.
