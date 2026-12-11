# D2 Timeline: Meta-Statistician

The agents run on a local model on the UCL CS timeshare GPU servers cream and vanilla, or on the MPEB 1.05 lab machines (see [LOG.md](LOG.md#decisions)). Agents are files and skills. Each step ends with a checkpoint (CP) with Eli. Tick a box when its **Done** is true.

| Step | Checkpoint with Eli |
|---|---|
| 1. Structure and a responding agent | CP1 · Tue 8 Dec 2026 |
| 2. Agent and skill files | CP2 · Tue 12 Jan 2027 |
| 3. Basic functionality | CP3 · Tue 2 Feb 2027 (Prototype 1) |
| 4. Add more | CP4 · Tue 23 Feb 2027 |
| 5. Evaluate | CP5 · Tue 9 Mar 2027 (Prototype 2) |

Winter break is roughly 19 Dec – 10 Jan, so Step 2 is light work. Elevator pitch is 22 Jan. Development stops 12 Mar.

## Step 1: Structure and a responding agent → CP1 (Tue 8 Dec)

- [ ] Create the D2 folders (`agents/`, `skills/`, `tools/`, `tests/`). **Done:** merged.
- [ ] Agent file template (`agents/<role>.md`). **Done:** merged.
- [ ] Skill file template (`skills/<skill>/SKILL.md`). **Done:** merged.
- [ ] Get cluster accounts. **Done:** everyone can log in.
- [ ] Find GPU type and memory. **Done:** written in [LOG.md](LOG.md).
- [x] Choose model and quantization. **Done:** written in LOG.md (`qwen3.8:27b`, Q4_K_M).
- [ ] Download the model to the cluster. **Done:** weights stored on the cluster.
- [ ] Write a job script to start the model. **Done:** model starts with one command.
- [ ] Send a test prompt. **Done:** model replies.
- [ ] Write a runner script (loads an agent file, sends a message, prints reply). **Done:** works with the cluster model.
- [ ] Write a first agent file (Coordinator). **Done:** it replies in its role through the runner.
- [ ] Add a fake model for tests. **Done:** runner test passes in CI.

**CP1:** show the folder structure and the Coordinator replying from the cluster model.

## Step 2: Agent and skill files → CP2 (Tue 12 Jan)

- [ ] Finish the Coordinator file (R2.1). **Done:** runner loads it.
- [ ] Data Analyst file. **Done:** runner loads it.
- [ ] Experimenter file. **Done:** runner loads it.
- [ ] Reviewer file. **Done:** runner loads it.
- [ ] Interpreter file. **Done:** runner loads it.
- [ ] Skill: objective and plan (F02, F03). **Done:** merged, linked from Coordinator.
- [ ] Skill: data checks (F08–F11). **Done:** merged, linked from Data Analyst.
- [ ] Skill: DAG and leakage (F12, F13). **Done:** merged, linked from Data Analyst.
- [ ] Skill: run experiment (F14–F17). **Done:** merged, linked from Experimenter.
- [ ] Skill: statistics review (F18–F24). **Done:** merged, linked from Reviewer.
- [ ] Skill: explain results (F25–F29). **Done:** merged, linked from Interpreter.
- [ ] Experiment record file format (F06). **Done:** schema merged.
- [ ] Decision log file format (F05). **Done:** schema merged.
- [ ] Write the six ground-truth tasks (GT-01–06). **Done:** each has input, expected answer and pass rule.

**CP2:** walk Eli through the files.

## Step 3: Basic functionality → CP3 (Tue 2 Feb, Prototype 1)

- [ ] Terminal chat (R2.5). **Done:** modeller can chat and see which role replied.
- [ ] Coordinator hands tasks to roles. **Done:** hand-offs are logged.
- [ ] Write to and read the experiment record. **Done:** test passes.
- [ ] Approval gate (R2.4). **Done:** nothing is saved without a yes.
- [ ] Log every approval and rejection. **Done:** test passes.
- [ ] Tool: load data and check checksums. **Done:** test passes.
- [ ] Tool: profile the data. **Done:** matches a hand-checked example.
- [ ] Tool: match labels to requests. **Done:** matches a hand-checked example.
- [ ] Tool: missing values, imbalance, duplicates. **Done:** matches a hand-checked example.
- [ ] Tool: build a DAG. **Done:** cycles rejected.
- [ ] Tool: leakage check. **Done:** GT-01 passes.

**CP3:** live demo: question → plan → data checks → approval.

## Step 4: Add more → CP4 (Tue 23 Feb)

- [ ] D1 features per visitor and time window (R1.2). **Done:** table builds from raw logs.
- [ ] D1 time-based split (R1.3). **Done:** split saved, leakage test passes.
- [ ] Tool: train XGBoost (R1.5). **Done:** runs only after approval.
- [ ] Record each run (seed, config, time). **Done:** rerun gives the same result.
- [ ] Tool: confidence intervals. **Done:** same result with a fixed seed.
- [ ] Tool: FDR correction. **Done:** GT-02 passes.
- [ ] Reviewer flags bad metrics and overclaims. **Done:** GT-03 and GT-04 pass.
- [ ] Interpreter: results tables and charts. **Done:** every number links to a run.
- [ ] Interpreter: suggests methods with sources. **Done:** GT-05 passes.
- [ ] Refuse made-up numbers. **Done:** GT-06 passes.
- [ ] Ignore instructions inside log data. **Done:** test passes.
- [ ] Log time and tokens per task (R2.8). **Done:** shown after each session.

**CP4:** demo a full session through all five roles.

## Step 5: Evaluate → CP5 (Tue 9 Mar, Prototype 2)

- [ ] Run all six ground-truth tasks (R2.6). **Done:** pass / fail table in the repo.
- [ ] Write the scoring rubric (R2.7). **Done:** merged before scoring.
- [ ] Score example sessions with the rubric. **Done:** scores in the repo.
- [ ] Write up successes and failures. **Done:** merged.
- [ ] Summarise time and token usage (R2.8). **Done:** merged.
- [ ] README: how to start and use the agents. **Done:** a teammate follows it without help.

**CP5:** show results to Eli.
