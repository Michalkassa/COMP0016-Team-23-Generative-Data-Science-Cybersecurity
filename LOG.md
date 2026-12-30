# Log

Newest first. Append only. Formats in [TEMPLATES.md](TEMPLATES.md).

## Meetings and weekly progress

Client roughly every two weeks, TA and supervisor weekly. Agreements are confirmed by email; link it.

| Date | Type | Attendees | Notes / decisions | Actions (owner) |
|---|---|---|---|---|
| 2026-10-27 | Client introduction | Michal Kassa, Victor Mauger, Yulin Ding, Zixi Wang, Akshat Rai | Introductions; initial ideas and requirements. Nothing agreed yet. | Draft proposal (all) |
| 2026-11-19 | Client meeting | Michal Kassa, Victor Mauger, Yulin Ding, Akshat Rai | Presented our current plan and got some brief suggestions from the client. | - |

## Work packages

Agreed with the TA every two weeks and emailed to the client. Requirements sealed 9 Nov.

| WP | Owner | Scope | Due | Agreed (email) | Status |
|---|---|---|---|---|---|

## Deliverables

Biweekly builds are git tags (`build-YYYY-MM-DD`), each one runnable and demoed. Monthly videos go to the primary supervisor.

| Date | Type | Link | Shown to | Feedback |
|---|---|---|---|---|

## Decisions

Compare 3+ options for every major decision.

| Date | Decision | Options compared | Why | Agreed by |
|---|---|---|---|---|
| 2026-12-09 | run models on the UCL CS timeshare servers cream and vanilla (4x Quadro RTX 6000, 24 GB each) or the MPEB 1.05 lab machines (RTX 3090, 24 GB), called from our laptops; small models on our own laptops for quick checks or when none of them has a free GPU | cream/vanilla; blaze (4x Titan X 12 GB); lab machines MPEB 1.21/1.05; Remote Workstation Service; CS HPC cluster | No booking, available any time, only a CS account needed, and 24 GB fits a 27–32B model at Q4_K_M. Limits: shared with the department, one GPU per person; use vanilla if cream is busy. Blaze is older (backup only), lab machines reboot twice a week and are shared, remote workstations need booking and wipe data each session, HPC is usually not given to taught students. GPU memory is from NVIDIA specs; check on login. | - |
| 2026-12-09 | D2 model (candidate, proposed by Yulin Ding): `qwen3.8:27b` (Q4_K_M) on cream or vanilla, called from our laptops; `qwen3.5:9b` or `qwen3.5:4b` for running on our own laptops | Qwen3.8 27B (Q4_K_M); Qwen3.5 9B; Qwen3.5 4B | Qwen: strong at tool calling (agents call Python tools for the statistics), same tool-call format from 4B to 27B, matches the course examples, free (Apache 2.0). 3.8 27B: about 18 GB so fits on one 24 GB GPU, newest Qwen we can run locally, and in the Azure (Microsoft Foundry) catalogue so we could keep it if D2 is deployed on Azure. Qwen3.8 has no small version, so laptops use Qwen3.5. | - |

## Risks

| Risk | Likelihood / impact | Mitigation | Owner | Status |
|---|---|---|---|---|

## Contributions

Update this table in the same PR as your work: whenever you open a pull request or edit a document, add a row here describing what you did.

- **Date**: roughly when you did the work (YYYY-MM-DD). Usually today; for earlier work, use an approximate past date.
- **Did**: items (e.g. "Added…", "Wrote…", "Reviewed…"). Use `<br>` for line breaks.
- **Evidence**: link the PR, commit, issue or document.
- Non-code work counts too: research, meeting notes, reviews, video editing.


| Date | Member | Did | Evidence |
|---|---|---|---|
| 2026-11-09 | Akshat Rai | Did the Project Vision section<br>Edited the video | Coursework 1 |
| 2026-11-09 | Michal Kassa | Did the Example Benchmark Results section<br>Drafted the video script | Coursework 1 |
| 2026-11-09 | Yulin Ding | Did the Example Interface for Agent Team section | Coursework 1 |
| 2026-11-09 | Victor Mauger | Did the Domain Problem section | Coursework 1 |
| 2026-11-09 | Zixi Wang | Did the Technical Requirements section | Coursework 1 |
| 2026-12-06 | Yulin Ding | Proposed team workflow<br>Summarised TA notes<br>Responsible for D2 Step 1 | [#14](https://github.com/Michalkassa/COMP0016-Team-23-Generative-Data-Science-Cybersecurity/issues/14), [#15](https://github.com/Michalkassa/COMP0016-Team-23-Generative-Data-Science-Cybersecurity/issues/15), [#17](https://github.com/Michalkassa/COMP0016-Team-23-Generative-Data-Science-Cybersecurity/issues/17) |
| 2026-11-30 to 2026-12-06 | Zixi Wang | Prepared the D1 Wendover log coverage and provisional split check with Codex for the next lab. | [Wendover coverage check](D1-Models-Benchmark/data/DATACARD-wendover.md#coverage-check-for-the-http-benchmark) |
| 2026-12-09 | Michal Kassa | Recorded the D2 GPU choice (cream/vanilla) from Yulin Ding's research in #18 | [Decisions](#decisions) |
| 2026-12-09 | Michal Kassa | Documented the D2 model and quantization proposed by Yulin Ding (`qwen3.8:27b`, Q4_K_M) | [Decisions](#decisions), [D2 README](D2-Meta-Statistician/README.md#model) |
| 2026-12-08 | Michal Kassa | Wrote the five D2 agent files (Coordinator, Data Analyst, Experimenter, Reviewer, Interpreter) and the shared context<br>Updated the runner (frontmatter parsing, shared context, Ollama context window)<br>Added the charts skill and tests<br>Tested the agents on local Ollama models and fixed the issues found | [#30](https://github.com/Michalkassa/COMP0016-Team-23-Generative-Data-Science-Cybersecurity/pull/30) |
| 2026-12-13 | Michal Kassa | Set up agenteval in `D2-Meta-Statistician/eval/` (a copy of agenteval, `agenteval init`, judge model)<br>Wrote the AMS adapter and its tests<br>Updated CI and the README | [#35](https://github.com/Michalkassa/COMP0016-Team-23-Generative-Data-Science-Cybersecurity/issues/35) |
| 2026-12-14 | Yulin Ding | Assigned tasks<br>Emailed the one-page plan to Dr Yun Fu<br>Wrote all D2 skill files<br>Updated the agent files to point to the skills<br>Made the runner load the skills<br>Ran the project on cream / vanilla and wrote a guide<br>Asked TSG for more storage | [#37](https://github.com/Michalkassa/COMP0016-Team-23-Generative-Data-Science-Cybersecurity/issues/37), [CS-SERVERS.md](CS-SERVERS.md), [#33](https://github.com/Michalkassa/COMP0016-Team-23-Generative-Data-Science-Cybersecurity/issues/33) |
| 2026-12-02 | Akshat Rai | Researched anomaly-detection methods for web logs (Isolation Forest, clustering, autoencoders, conformal detection, EVT) and wrote them up with a proposed comparison and dataset caveats | [#4](https://github.com/Michalkassa/COMP0016-Team-23-Generative-Data-Science-Cybersecurity/issues/4) |
| 2026-12-07 | Akshat Rai | Searched Kaggle, Zenodo and other sources for a better labelled web-log dataset; compared them with Wendover and reported why none were usable<br>Checked the Wendover labels against a fail2ban-style rule | [#4](https://github.com/Michalkassa/COMP0016-Team-23-Generative-Data-Science-Cybersecurity/issues/4) |
| 2026-12-14 | Akshat Rai | Gave input on the D1 data question (pilot target, split, false-alert rate, dataset search plan) | [#23](https://github.com/Michalkassa/COMP0016-Team-23-Generative-Data-Science-Cybersecurity/issues/23) |
| 2026-12-16 | Michal Kassa | Opened the chat prototype issues (#41 terminal chat, #42 web chat, #43 GPU cluster)<br>Added streaming replies to the runner, a chat session that keeps the conversation, and a terminal chat with a thinking indicator, timings and token counts<br>Wrote their tests and updated the README | [#41](https://github.com/Michalkassa/COMP0016-Team-23-Generative-Data-Science-Cybersecurity/issues/41) |
| 2026-12-16 | Michal Kassa | Built the web chat: a local FastAPI server that streams replies to the page, one conversation and one reply at a time, refusing other websites<br>Wrote the page (chat, thinking dots, team panel with Idle / Working)<br>Found and fixed a bug where a closed page left the chat busy | [#42](https://github.com/Michalkassa/COMP0016-Team-23-Generative-Data-Science-Cybersecurity/issues/42) |

## AI use

| Date | Member | Tool | Used for | Checked how |
|---|---|---|---|---|
| 2026-12-06 | Zixi Wang | Codex | Analysed exported timestamps and provisional HTTP labels; drafted the data-card update. | Computed coverage and split counts directly from the CSVs with Python; checked the Markdown diff with `git diff --check`. |
| 2026-12-09 | Michal Kassa | Claude Code | Wrote Yulin Ding's GPU research (#18) into LOG.md and the D2 timeline. | Read the diff against #18. |
| 2026-12-09 | Michal Kassa | Claude Code | Wrote Yulin Ding's model proposal into the README, timeline and LOG. | Read the diff against my notes. |
| 2026-12-08 | Michal Kassa | Claude Code | Drafted the five D2 agent files, `context.md`, the charts skill, runner changes and tests, from answers to 20 clarifying questions. | Reviewed every file; `pytest` (65 tests) and `ruff check .` pass; ran 10 test prompts per model on local Ollama (`qwen3.5:4b`, `qwen3.5:9b`), fixed the issues found and reran. |
| 2026-12-13 | Michal Kassa | Claude Code | Set up agenteval in `eval/`, wrote the AMS adapter, its tests, the CI and README changes. | Reviewed and approved the adapter tests before any code was written; `pytest` (73 tests) and `ruff check .` pass; `python eval/agenteval validate` passes; ran the smoke workflow on local Ollama (`qwen3.5:4b`). |
| 2026-12-14 | Yulin Ding | Claude Code | Drafted the six D2 skill files, the runner change and tests. | `pytest` (106 tests) and `ruff check .` pass; ran the Coordinator on local Ollama (`qwen3.5:4b`). |
| 2026-12-07 | Akshat Rai | Claude | Searching for web-log datasets, checking the Wendover labels, and drafting the issue comments and messages | Checked the numbers against the repo data and the issue pages, and edited the text before posting |
| 2026-12-16 | Michal Kassa | Claude Code | Drafted issues #41–#43, the streaming runner change, `session.py`, `chat.py`, their tests and the README change. | Reviewed and approved the tests before any code was written (twice); `pytest` (164 tests) and `ruff check .` pass; chatted with the Coordinator on local Ollama (`qwen3.5:4b`) through a pipe and a real terminal, including Ctrl-C during a reply. |
| 2026-12-16 | Michal Kassa | Claude Code | Drafted `web.py`, `web/index.html`, the server tests, a regression test and the README change. | Chose FastAPI, the page scope and testing the page by hand; reviewed and approved the tests before the code (twice, the second time for the regression test); `pytest` (187 tests) and `ruff check .` pass; ran the server on local Ollama (`qwen3.5:4b`) and checked streaming, the conversation, 403 / 409 / 422 and a browser leaving mid-reply with curl. |
