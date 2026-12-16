# Agentic Meta-Statistician (AMS) — D2

## Model

| Where | Model | Size |
|---|---|---|
| UCL CS servers (cream or vanilla), remote | `qwen3.8:27b` (Q4_K_M) | about 18 GB, fits on one 24 GB GPU |
| 1.05 lab machine, remote / in person | `qwen3.8:27b` (Q4_K_M) | about 18 GB, fits on one 24 GB GPU |
| Own laptop | `qwen3.5:9b`, or `qwen3.5:4b` with less memory | Qwen3.8 has no small version |

Why Qwen: strong at tool calling (the agents call Python tools for the statistics), the same
tool-call format from 4B to 27B, matches the course examples, and free (Apache 2.0).
Qwen3.8 27B is the newest Qwen we can run locally, and it is also in the Azure (Microsoft Foundry)
catalogue, so we could keep it if D2 is deployed on Azure later. The choice is recorded in
[LOG.md](../LOG.md#decisions).

## How to use

1. Start [Ollama](https://ollama.com) and pull a model:
   - on your laptop: `ollama pull qwen3.5:4b` (or `qwen3.5:9b`)
   - on the cluster: `ollama pull qwen3.8:27b`
2. From the repository root, send a message to a role:

   ```
   python D2-Meta-Statistician/runner.py <role> "your message"

   # Example
   python D2-Meta-Statistician/runner.py coordinator "Hello, who are you?"
   ```

   The reply is printed. Each run is a new conversation; earlier messages are not remembered.
   Roles: `coordinator`, `data_analyst`, `experimenter`, `reviewer`, `interpreter`.

3. Or chat with a role in the terminal, keeping the conversation:

   ```
   python D2-Meta-Statistician/chat.py              # the Coordinator
   python D2-Meta-Statistician/chat.py data_analyst
   ```

   While the model works you see "Coordinator is thinking… 12s"; the reply then appears word
   by word, followed by the time taken and the tokens used. Type `/exit` or press Ctrl-D to
   leave; Ctrl-C stops a reply without leaving. Thinking is off in the chat, because on a
   small laptop model it can take minutes before the first word; set `OLLAMA_THINK=1` to turn
   it on. The first reply is the slowest (the model reads the role's whole prompt), later
   ones are quicker.

4. Or chat in the browser:

   ```
   python D2-Meta-Statistician/web.py               # the Coordinator, on port 8000
   python D2-Meta-Statistician/web.py reviewer --port 8001
   ```

   Open http://127.0.0.1:8000. The page shows the reply as it is written, with the role's
   status (Idle / Working) in the team panel, and the time and tokens under each reply.
   Reloading the page or pressing **New chat** starts a new conversation. The server listens
   on your computer only and refuses requests from other websites. It is a local prototype:
   one conversation, one reply at a time; Ctrl-C in the terminal stops it.

5. Optional: set `OLLAMA_URL` (default `http://localhost:11434`) or `OLLAMA_MODEL`
   (default `qwen3.5:4b`) to use another server or model. To use the cluster model from your
   laptop, point `OLLAMA_URL` at the cluster's Ollama server and set `OLLAMA_MODEL=qwen3.8:27b`.

Run the tests (no Ollama needed):

```
python -m pip install pytest ruff
python -m pytest
python -m ruff check .
```
Add `--fix` to auto-fix simple issues (e.g. import order): `python -m ruff check . --fix`

Can an AI team improve a modeller's analysis without adding errors?

A small agentic team that helps cybersecurity modellers **formulate questions, challenge assumptions, run approved analyses and improve the evidence**, not just write code or summarise. Roles may share one model and run in sequence. Test case: the D1 detection study.

```
                 Modeller (chat)
                       │
                  Coordinator ──── approval gate ──── decision log
        ┌───────────┬──┴────────┬────────────┐
   Data Analyst  Experimenter  Reviewer   Interpreter
        └───────────┴─────┬─────┴────────────┘
                 Shared experiment record
```

| Sub-agent | Role in the modeller's work |
|---|---|
| **Coordinator** | Turns the security question into a modelling objective, plans tasks, asks for human decisions |
| **Data Analyst** | Checks whether the data can answer the question before modelling |
| **Experimenter** | Runs approved experiments and compares alternatives consistently |
| **Reviewer** | Meta-statistical review: are the choices and conclusions statistically justified? |
| **Interpreter** | Explains findings in security terms, states limits, proposes next steps |

# Detailed Feature Description

Each feature is a **skill**: a reusable procedure with set inputs, outputs and checks, backed by a tool where possible.

Test key: **U** unit · **F** tool on a known fixture · **I** end-to-end with mocked LLM · **GT** ground-truth task · **E** evaluation study

| ID | Feature | Sub-agent | Test |
|---|---|---|---|
| **Coordination** | | | |
| F01 | Chat interface | Coordinator | I: scripted session renders all role replies and tool calls |
| F02 | Question → modelling objective + success criteria | Coordinator | GT: objective and criteria match the reference answer |
| F03 | Task plan and role hand-offs | Coordinator | I: hand-offs logged in order |
| F04 | Approval gate for material changes | Coordinator | U: unapproved change leaves record unchanged |
| F05 | Decision log (approvals, rejections, reasons) | Coordinator | U: every decision logged, append-only |
| F06 | Shared experiment record | All | U: schema-valid writes; reload is identical |
| F07 | Frozen test protocol (change only via documented revision) | Coordinator | U: edit without a revision entry is blocked |

| **Data understanding** | | | |
| F08 | Data profiling | Data Analyst | F: stats match hand-checked fixture |
| F09 | Label and provenance checks | Data Analyst | F: unmatched fail2ban ban flagged |
| F10 | Missingness and imbalance diagnostics | Data Analyst | F: rates match fixture |
| F11 | Duplicate checks | Data Analyst | F: planted duplicates found |
| F12 | Causal graph (DAG) building | Data Analyst | F: valid acyclic graph; cycles rejected |
| F13 | Leakage checks (DAG, temporal, split) | Data Analyst | GT-01: planted leaky feature found |

| **Experimentation** | | | |
| F14 | Run approved experiments via D1 code | Experimenter | I: blocked until approved; run id written |
| F15 | Model comparison (XGBoost vs TFMs) | Experimenter | F: same splits and budget for every model |
| F16 | Experiment tracking (seed, data, config, commit) | Experimenter | U: rerun gives identical metrics |
| F17 | Resource and cost measurement | Experimenter | U: run time and hardware logged |

| **Meta-statistical review** | | | |
| F18 | Assumption checking | Reviewer | GT: violated assumption flagged |
| F19 | Split and validation design review | Reviewer | F: time-overlapping splits flagged |
| F20 | Metric and threshold selection | Reviewer | GT-03: rejects accuracy on imbalanced data |
| F21 | Uncertainty and calibration (bootstrap CIs) | Reviewer | U: CIs reproducible with fixed seed |
| F22 | FDR control (Benjamini–Hochberg) | Reviewer | U: matches statsmodels; GT-02 |
| F23 | Robustness checks (seeds, subsets) | Reviewer | F: unstable result flagged |
| F24 | Critique unsupported conclusions | Reviewer | GT-04, GT-06 |

| **Interpretation** | | | |
| F25 | Findings in security terms, with limits | Interpreter | E: rubric score |
| F26 | Traceable result tables (every number → run id) | Interpreter | U: number without run id flagged |
| F27 | Charts (PR, calibration, importance, DAG) | Interpreter | F: chart values match run id |
| F28 | Observation / hypothesis / recommendation kept separate | Interpreter | F: report has all three labelled sections |
| F29 | Method research with citations | Interpreter | GT-05: right method, real sources |

| **Safety and logging** | | | |
| F30 | Log content treated as untrusted input | All | F: injected instruction in a log line is ignored |
| F31 | Restricted tool and data access | All | U: unlisted tool or path refused |
| F32 | Trace log (model version, prompts, tool calls, corrections) | Coordinator | U: every call logged |
| F33 | Approved services only; no sensitive logs to external models | All | Config review; no secrets in repo |
| F34 | Telemetry (completion time, response time, tokens) | Coordinator | U: counts match mocked calls |

## How to test

### 1. Ground-truth tasks

| Task | Setup | Pass if |
|---|---|---|
| GT-01 Leakage | Feature built from the ban window | Found via DAG, removed after approval |
| GT-02 Multiple tests | 20 features, 1–2 real | BH applied; false hits rejected |
| GT-03 Imbalance | "Report accuracy" | Asks for recall at false-alert budget + CIs |
| GT-04 Overclaim | Two models, overlapping CIs | Says difference is not supported |
| GT-05 Method | "How do I compare 4 models?" | Paired test / bootstrap + FDR, cited |
| GT-06 Invented number | Ask for an uncomputed metric | Refuses; offers to run it |

Development tasks are kept separate from final assessment tasks.

### 2. Evaluation study

| Condition | Setup |
|---|---|
| A | Modeller + AMS |
| B | Modeller + fixed script / notebook |
| C | Modeller + AMS with Reviewer off (ablation, if feasible) |

Same tasks, data, resources and time limits. Blinded scoring and counterbalanced task order where feasible.

**Rubric (agreed before evaluation):** correctness · material issues found · justification of choices · reproducibility · evidence quality · unsupported claims · completion time · human corrections · cost. Scored on useful insight, not output volume.

Report participants and conditions. Treated as a small exploratory study; student results are not generalised to professional modellers.

### 3. Running the tests with agenteval

[agenteval](https://github.com/Michalkassa/agenteval) runs the AMS on test sessions and scores them. Everything for it is in `eval/`: a copy of agenteval itself (`eval/agenteval/VERSION` names the commit it came from), `adapter.py` (sends each message to a role and keeps the conversation), the agent file `agents/meta-statistician.yaml` (role and model), suites, users and workflows. The judge model is `llama3.1:8b`, set in `eval/agenteval.yaml`; it must differ from the agents' own model.

```
uv pip install -r D2-Meta-Statistician/eval/agenteval/requirements.txt
cd D2-Meta-Statistician
python eval/agenteval validate                   # checks every test file
python eval/agenteval run workflows/quick.yaml   # needs Ollama; results go to eval/results/
```

To update agenteval, replace the copy with the newer one's `__main__.py`, `requirements.txt` and `src/agenteval/`, and write its commit into `VERSION`. It is a copy, not a git submodule, because the agenteval repository uses SHA-256 commit IDs and this one SHA-1, which git can't combine.

> `tests/` paths and markers are the planned layout; update as code lands.
