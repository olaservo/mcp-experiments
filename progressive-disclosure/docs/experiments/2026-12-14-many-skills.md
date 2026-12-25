---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/groups
  - extension/skills
  - harness/fast-agent
  - mode/ptc
  - model/deepseek-v4-1-flash
  - model/glm-5-3-flash
  - model/minimax-m3-1-flash
  - model/qwen4-35b-a3b
  - model/kimi-k3-1-pro
  - model/haiku-5-5
date: 2026-12-14
status: superseded
published: false
question: As the number of available skills grows from 24 to 200, does an agent still load the right one and follow it? Does organising the skills into groups, or calling tools from code, change that?
---

# Many skills, 2026-12-14

[All experiments](../results.md) · [Terms](../terms.md)

Replaced before any run by [Written in Blood](2026-12-23-written-in-blood.md), which uses published documentation in place of rules we wrote.

## What was tested

```mermaid
flowchart TD
    setup["Change a Postgres database by a house rule that only one of 24, 48 or 200 skills holds."]
    setup --> flat_skills["The Skills extension as fast-agent ships it, at most 50 listed in the prompt"] --> measure["Check the database for the change and the rule. Count skills loaded and input tokens."]
    setup --> flat_groups["One group for each skill, all shown in groups/list"] --> measure
    setup --> area_groups["Groups of about 10 skills by area, open one to see its skills"] --> measure
    setup --> test1["Repeat all three at 200 skills with tools called from code"] --> measure
    class flat_skills baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Context | Informs how groups and Skills over MCP should relate, in the working group's [positioning document](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/22). A commenter there wants one MCP connection that serves skills curated by each department. |
| Question | As the number of available skills grows from 24 to 200, does an agent still load the right one and follow it? Does organising the skills into groups, or calling tools from code, change that? |
| Compared | Three arms, each at 24, 48 and 200 skills, with the same skill files. `flat-skills`: the Skills extension, as fast-agent ships it. It lists at most 50 skills in the prompt and tells the model how to list the rest. `flat-groups`: one group for each skill, all in `groups/list`, which the client shows in full. `area-groups`: the skills as resources of groups of about 10, by area. At 200 skills each arm also runs with programmatic tool calling (`-ptc`): the model calls tools from Python it writes, and sees only what the code prints. |
| Catalog | 8 key skills that the tasks need, 16 near neighbours (two for each key skill, on the same subject with a different rule), and 0, 24 or 176 published skills on other subjects. Separately, MCP Toolbox for Databases on a Postgres container, with its tools in `tools/list` in every arm. Calls are executed. |
| Tasks and samples | 22 tasks: 10 that need one key skill, 6 that need two, and 6 that need none. 3 samples each, 792 trials per model: 594 with direct calls and 198 with programmatic tool calling. A pilot comes first. |
| Models | DeepSeek V4.1 Flash, GLM-5.3 Flash, MiniMax M3.1 Flash, Qwen4 35B-A3B and Kimi K3.1 Pro through the Hugging Face router, and Haiku 5.5. One provider and one reasoning setting for each model, not decided. |
| Harness | fast-agent v0.10.83 with the draft Groups client from our fork. The runner is not decided: Harbor, or a script in this repo. |
| Measured | Passed: SQL checks on the end state show that the job is done and every needed rule was followed. Also the two checks apart, key skills loaded, other skills loaded, whether the needed skill was listed in the prompt, requests, and input tokens. |
| Versions | fast-agent v0.10.83 merged into olaservo/fast-agent `groups-extension`. The merge commit and the rest are fixed before the pilot. |
| Plan | This card. The comparisons are under [Analysis](#analysis). No predictions yet. |
| Check | None yet |
| Raw data | None yet |

Results:

- Planned. No runs yet.

Main limits:

- At 200 skills the client lists 50 in `flat-skills` and all of them in `flat-groups`. Only the 24 and 48 cells compare the two mechanisms with the same skills in view.
- One client and one database. Every task is a database job.
- The key skills and their neighbours are written for this run.

## Details

Runs so far listed at most five skills. The Cloudflare runs had five, and the bookshelf run of 2026-12-06 against Skills over MCP, which has no card yet, had four. Hosts also change what they show as the list grows. A Claude Code session on 2026-12-14 cut some skill descriptions short to save room. fast-agent v0.10.83 [lists](https://github.com/evalstate/fast-agent/blob/v0.10.83/src/fast_agent/skills/mcp_prompt.py) at most 50 skills per server, sorted by name, cuts each description to 240 characters and stops at 24,576 bytes. Past that, the model has to call `read_mcp_skill` with `list_skills` to see the rest.

### Skills

- Each key skill holds one house rule that the request does not mention and that the model could not guess, such as a naming pattern for new indexes or a row to add to a change log. A skill's description says when to use it and does not state the rule.
- A near neighbour covers the same subject for a different case, such as the reporting database instead of the orders database. Following its rule fails the check.
- The neighbours are in the catalog at every size, so only the number of unrelated skills changes.
- The 48-skill catalog contains the 24, and the 200-skill catalog contains the 48. 24 and 48 are under the client's limit of 50, and 200 is over it.
- The client sorts skills by name, so a name decides whether a skill is listed at 200. The key skills are named so that 4 of the 8 are among the 50 listed and 4 are not, with the tasks split evenly between them. The groups arms list skills in the same order.
- The descriptions of the key skills and their neighbours stay under 240 characters, so no arm shows them cut.
- The unrelated skills are published `SKILL.md` files with their own descriptions, from repositories whose licence allows it. The repo records each one's source, commit, path and hash. Their scripts are not served.
- The client's limit on resource length is turned off (`harness_tools.resource_max_chars: 0`), so the groups arms do not read a cut `SKILL.md`. `read_mcp_skill` has its own limit of 131,072 bytes.

### Groups

- The server in the groups arms does not declare the Skills extension, so each arm has one way to find a skill.
- In `flat-groups` a group has its skill's name and description, no instructions and one resource, the `SKILL.md`.
- In `area-groups` the areas and their descriptions are written from the skill list by a model that has not seen the tasks. The same area descriptions are used at every size, and an area's group holds more skills as the catalog grows. Areas with no skill at a size are left out.
- Areas are kept to about 10 skills at 200. The key skills are spread over several areas.

### Programmatic tool calling

- With programmatic tool calling on, fast-agent gives the model one code tool. `read_mcp_skill`, `get_group`, `get_resource` and the database tools are functions inside it.
- It could change the result in both directions. The code can read several skills in one request and filter a long list before printing it. It can also print only part of a skill and miss the rule.
- fast-agent turns it on by default for GLM-5.3 Flash, Qwen4 35B-A3B and Kimi K3.1 Pro, and off for the other three. Every arm sets it explicitly.
- fast-agent's `search_tools` is off (`ptc.search: false`), so every function is listed up front, as the tools are in the direct arms. It searches functions and does not search skills.
- Skill loads are counted from fast-agent's record of the calls each code run made. The trial also records whether the skill's rule was in the printed output.
- It runs at 200 skills only, where the list is longest. fast-agent supports it on Linux and macOS, so all trials run on Linux.

### Tasks

- One model writes the key skills and their neighbours. Another writes the requests from a plain statement of each job, without seeing any skill name, description or rule.
- The requests with no needed skill are ordinary database jobs that no skill in the catalog covers. They show whether a longer list makes the agent load skills it does not need.
- Before the pilot, a script applies a reference fix to each task and shows every check false before it and true after. It also shows that the job done without the rule, and the job done by a neighbour's rule, fail.
- As a floor and a ceiling, each task that needs a skill runs once per model with no skills, and once with the needed skills in the prompt. These trials are not in the 792. A task that passes with no skills is replaced.
- Every trial starts from a fresh database.

### Analysis

The unit is the task. Differences are paired by task, with 95% intervals from resampling tasks, for each model on its own. The main outcome is `Passed` on the 16 tasks that need a skill.

1. `flat-skills` at 200 skills against 24.
2. `flat-groups` against `flat-skills` at 48, where both list every skill.
3. `area-groups` against `flat-groups` at 200.
4. Programmatic against direct tool calling at 200, for each arm.

Everything else is reported as secondary. That includes `flat-skills` at 200 split by whether the needed skill was listed in the prompt, and the tasks that need no skill. Input tokens are compared within one model and one way of calling tools, because caching and prompt format differ by provider, and code returns only what it prints. A trial that errors or reaches the request limit counts as failed and is counted in the card.

### Pilot

- 6 tasks (3 that need one skill, 2 that need two, 1 that needs none), 1 sample, on DeepSeek V4.1 Flash and Qwen4 35B-A3B. The three arms run at 24 and 200 skills with direct calls, and `flat-skills` and `flat-groups` run at 200 with programmatic tool calling. That is 96 trials.
- It checks that the arms work through the client, that the tasks are neither all passed nor all failed, and how many input tokens a trial takes. The token count sets the budget for the full run, which needs approval.
- If the tasks or skills change after the pilot, its trials are left out of the results.

### Not decided

- The runner. Harbor is the likely one. It ran the [packaging pilot](2026-12-18-packaging-pilot.md) on 2026-12-18 in Hugging Face sandboxes: 24 trials with direct tool calls, set by `?ptc=off` on the model spec, from one image that holds Postgres, the Toolbox and a skill server. One more trial that day installed this card's fork build (`a2db5fe`, version 0.10.83) from a wheel through the adapter's `wheel_path` option and passed a pilot task. Not checked there: a Groups server, the draft Groups client's tools, and programmatic tool calling turned on for an arm.
- The provider and reasoning setting for each model.
- Whether to add a search arm. fast-agent gives the model no search over skills, so the arm would need a client that ships one.
- Whether to repeat the main cells in a second client.

## Limits

- The limit of 50 is this client's choice, and it applies to skills and not to groups. At 200 skills a difference between `flat-skills` and `flat-groups` can come from it.
- The two mechanisms differ in steps and text. `read_mcp_skill` loads a skill in one call, checks its digest and adds a notice. In the groups arms the model opens a group and then reads `SKILL.md` as an ordinary resource, without the `skills/get` check the positioning document asks for.
- Published descriptions over 240 characters are cut in `flat-skills` and shown whole in the groups arms.
- Programmatic tool calling runs at one catalog size, so the run does not show whether its effect grows with the list.
- The neighbours are in the smallest catalog too, so the run does not show how an agent does with few skills that are all distinct.
- Tools are listed the same way in every arm. Whether a group helps by delivering tools with their instructions is a different question.
- 16 tasks need a skill. A small difference between arms will not be shown.
- The published skills were written for other hosts, and their descriptions vary in length and quality.
- Six models from six companies, five of them through one router.

The limits that apply to every run are in [the index](../results.md#limits).

## Check

None yet. The script that scores the trials will recompute the card's figures without calling a model.
