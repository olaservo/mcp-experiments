---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/groups
  - extension/skills
  - harness/fast-agent
  - model/deepseek-v4-1-flash
  - model/glm-5-3-flash
  - model/minimax-m3-1-flash
  - model/qwen4-35b-a3b
  - model/kimi-k3-1-pro
  - model/haiku-5-5
date: 2026-12-14
status: planned
question: As the number of available skills grows from 24 to 200, does an agent still load the right one and follow it? Does organising the skills into groups change that?
---

# Many skills, 2026-12-14

[All experiments](../results.md) · [Terms](../terms.md)

## What was tested

```mermaid
flowchart TD
    setup["Change a Postgres database by a house rule that only one of 24, 80 or 200 skills holds."]
    setup --> test1["List every skill in the prompt"] --> measure["Check the database for the change and the rule. Count skills loaded and input tokens."]
    setup --> test2["List one group for each skill"] --> measure
    setup --> test3["List groups by area, and open one to see its skills"] --> measure
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Context | Informs how groups and Skills over MCP should relate, in the working group's [positioning document](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/22). A commenter there wants one MCP connection that serves skills curated by each department. |
| Question | As the number of available skills grows from 24 to 200, does an agent still load the right one and follow it? Does organising the skills into groups change that? |
| Compared | Three arms, each at 24, 80 and 200 skills, with the same skill files and descriptions. `flat-skills`: skills installed through the Skills extension, every name and description in the prompt. `flat-groups`: one group for each skill, all at the top level of `groups/list`. `area-groups`: the skills as resources of groups of about 10, by area. `flat-skills` against `flat-groups` changes the mechanism, and `flat-groups` against `area-groups` changes the organisation. |
| Catalog | 8 key skills that the tasks need, 16 near neighbours (two for each key skill, on the same subject with a different rule), and 0, 56 or 176 published skills on other subjects. Separately, MCP Toolbox for Databases on a Postgres container, with its tools in `tools/list` in every arm. Calls are executed. |
| Tasks and samples | 22 tasks: 10 that need one key skill, 6 that need two, and 6 that need none. 3 samples each, 594 trials per model. A pilot comes first. |
| Models | DeepSeek V4.1 Flash, GLM-5.3 Flash, MiniMax M3.1 Flash, Qwen4 35B-A3B and Kimi K3.1 Pro through the Hugging Face router, and Haiku 5.5. One provider and one reasoning setting for each model, not decided. |
| Harness | A fork of fast-agent with the draft Groups extension. The runner is not decided: Harbor, or a script in this repo. |
| Measured | Passed: SQL checks on the end state show that the job is done and every needed rule was followed. Also the two checks apart, key skills loaded, other skills loaded, requests, and input tokens. |
| Versions | fast-agent fork olaservo/fast-agent `groups-extension`, at `42ebf1e06` when this was written. The rest is fixed before the pilot. |
| Plan | This card. The comparisons are under [Analysis](#analysis). No predictions yet. |
| Check | None yet |
| Raw data | None yet |

Results:

- Planned. No runs yet.

Main limits:

- The two mechanisms differ in more than the listing. The client reads an installed skill from a local file and a grouped skill with `resources/read`, and a group costs one more request.
- One client and one database. Every task is a database job.
- The key skills and their neighbours are written for this run.

## Details

Runs so far listed at most five skills. The Cloudflare runs had five, and the bookshelf run of 2026-12-06 against Skills over MCP, which has no card yet, had four. Hosts also change what they show as the list grows: a Claude Code session on 2026-12-14 cut some skill descriptions short to save room.

### Skills

- Each key skill holds one house rule that the request does not mention and that the model could not guess, such as a naming pattern for new indexes or a row to add to a change log. A skill's description says when to use it and does not state the rule.
- A near neighbour covers the same subject for a different case, such as the reporting database instead of the orders database. Following its rule fails the check.
- The neighbours are in the catalog at every size, so only the number of unrelated skills changes.
- The 80-skill catalog contains the 24, and the 200-skill catalog contains the 80. The order of the list is shuffled with a fixed seed, the same in every arm.
- The unrelated skills are published `SKILL.md` files with their own descriptions, from repositories whose licence allows it. The repo records each one's source, commit, path and hash. Their scripts are not served.
- Each `SKILL.md` written for this run stays under 4,000 characters, and the client's limit on resource length is turned off (`harness_tools.resource_max_chars: 0`), so no arm reads a cut skill.

### Groups

- In `flat-groups` a group has its skill's name and description, no instructions and one resource, the `SKILL.md`.
- In `area-groups` the areas and their descriptions are written from the skill list by a model that has not seen the tasks. The same area descriptions are used at every size, and an area's group holds more skills as the catalog grows. Areas with no skill at a size are left out.
- Areas are kept to about 10 skills at 200. The key skills are spread over several areas.

### Tasks

- One model writes the key skills and their neighbours. Another writes the requests from a plain statement of each job, without seeing any skill name, description or rule.
- The requests with no needed skill are ordinary database jobs that no skill in the catalog covers. They show whether a longer list makes the agent load skills it does not need.
- Before the pilot, a script applies a reference fix to each task and shows every check false before it and true after. It also shows that the job done without the rule, and the job done by a neighbour's rule, fail.
- As a floor and a ceiling, each task runs once per model with no skills, and once with the needed skills in the prompt. A task that passes with no skills is replaced.
- Every trial starts from a fresh database.

### Analysis

The unit is the task. Differences are paired by task, with 95% intervals from resampling tasks, for each model on its own. The main outcome is `Passed` on the 16 tasks that need a skill.

1. `flat-skills` at 200 skills against 24.
2. `flat-groups` against `flat-skills` at 200.
3. `area-groups` against `flat-groups` at 200.

Everything else is reported as secondary, including the 80-skill cells and the tasks that need no skill. Input tokens are compared within a model only, because caching and prompt format differ by provider. A trial that errors or reaches the request limit counts as failed and is counted in the card.

### Pilot

- 6 tasks (3 that need one skill, 2 that need two, 1 that needs none), three arms, 24 and 200 skills, 1 sample, on DeepSeek V4.1 Flash and Qwen4 35B-A3B. That is 72 trials.
- It checks that the arms work through the client, that the tasks are neither all passed nor all failed, and how many input tokens a trial takes. The token count sets the budget for the full run, which needs approval.
- If the tasks or skills change after the pilot, its trials are left out of the results.

### Not decided

- The runner. Harbor would give each trial its own containers and a recorded configuration. Its adapter for fast-agent has not been tried here.
- The provider and reasoning setting for each model.
- Whether to add a search arm. fast-agent lets the user search skills with a command and gives the model no search over them, so the arm would need code that no client ships.
- Whether to repeat the main cells in a second client.

## Limits

- The client installs skills to a local folder and lists each with its file path, so `flat-skills` has more text per skill than `flat-groups`. Part of any token difference comes from that.
- In the groups arms the client reads the listed `SKILL.md` as an ordinary resource. It does not confirm it with `skills/get` or check its digest, which the positioning document asks for.
- The neighbours are in the smallest catalog too, so the run does not show how an agent does with few skills that are all distinct.
- Tools are listed the same way in every arm. Whether a group helps by delivering tools with their instructions is a different question.
- 16 tasks need a skill. A small difference between arms will not be shown.
- The published skills were written for other hosts, and their descriptions vary in length and quality.
- Six models from six companies, five of them through one router.

The limits that apply to every run are in [the index](../results.md#limits).

## Check

None yet. The script that scores the trials will recompute the card's figures without calling a model.
