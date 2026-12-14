---
name: skill-name         # same as the folder name, e.g. data-checks
description: When to use this skill, in one sentence.
---

<!--
Template for a skill. Copy this folder to skills/<skill-name>/ and fill in SKILL.md.
List the skill in the agent file that uses it, under skills: [...].
-->

# <Skill name>

## Inputs
- What the agent needs before starting (e.g. dataset path, question)

## Steps
1. First step (name the tool to call, if any)
2. ...

## Rules
- The judgement rules for this task: thresholds, defaults, what counts as a
  problem and how severe it is

## Output
- What the agent gives back (e.g. a table, a yes/no with reason)

## Checks
- How to tell the result is right (e.g. row counts match)

## Example
- One short example of input and the expected output
