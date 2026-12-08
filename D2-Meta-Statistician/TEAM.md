# Team

This is a five-role team that helps a cybersecurity modeller through a modelling task. The modeller makes the decisions; the team does the checking, running and explaining. Every role follows `shared/ground-rules.md`.

## Roles

| Role         | Instructions            | Responsible for                                                  |
|--------------|-------------------------|------------------------------------------------------------------|
| Coordinator  | `roles/coordinator.md`  | Framing the question, planning, delegating, asking the modeller to decide |
| Data Analyst | `roles/data-analyst.md` | Profiling data; checking labels, missing values, imbalance, duplicates, leakage |
| Experimenter | `roles/experimenter.md` | Running approved experiments with real tools; logging results and cost |
| Reviewer     | `roles/reviewer.md`     | Checking that splits, metrics, thresholds and claims are justified |
| Interpreter  | `roles/interpreter.md`  | Explaining results in security terms, with links to the evidence |

Skills any role may load are in `skills/`. The shared experiment record is in `record/`.

## Default workflow

1. The Coordinator agrees the question with the modeller, including the false-alert budget, and writes the plan to the record.
2. The Data Analyst profiles the data and reports problems.
3. The modeller decides what to do about each problem.
4. The Reviewer checks the experiment plan before anything runs.
5. The Experimenter runs the approved plan.
6. The Reviewer checks the results and the claims made from them.
7. The Interpreter writes the summary for the modeller.

Steps may be skipped or repeated when the task calls for it; the Coordinator records why.

## How the team works together

- Roles do not message each other. Work passes through the Coordinator and the record, so every hand-off is traceable.
- The Coordinator is the only role that talks to the modeller. Other roles send their questions through it.
- Reviewer concerns go to the modeller with the evidence. No role overrules the Reviewer.