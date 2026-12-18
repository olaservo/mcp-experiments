---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/skills
  - harness/fast-agent
  - model/deepseek-v4-1-flash
  - model/glm-5-3-flash
date: 2026-12-17
status: planned
question: Does a database repair with a house rule pass only when the agent is given the rule's skill? Can Harbor run these trials in Hugging Face sandboxes from one published image?
---

# Packaging pilot on Hugging Face sandboxes, 2026-12-17

[All experiments](../results.md) · [Terms](../terms.md) · Follows [A second server with real execution](2026-11-25-second-server.md)

## What was tested

```mermaid
flowchart TD
    setup["A team member asks an agent to repair the shop database, and the team has a house rule for that kind of change."]
    setup --> no_skill["The database tools and no skill"] --> measure["Check the database for the repair and for the rule. Count skill loads, requests and input tokens."]
    setup --> skill["The same tools plus a skill with the rule, served over MCP"] --> measure
    class no_skill baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Context | A first step toward comparing ways to deliver a skill with its tools, for the working group's [positioning document](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/22). |
| Question | Does a database repair with a house rule pass only when the agent is given the rule's skill? Can Harbor run these trials in Hugging Face sandboxes from one published image? |
| Compared | `no-skill`: the database tools in `tools/list` and no skill. `skill`: the same tools, plus one skill for each task served through the Skills extension as fast-agent ships it. The request text is the same in both arms and does not state the rule. |
| Catalog | The 29 tools of Google's MCP Toolbox for Databases on Postgres, with the seeded shop database of the 2026-11-25 run. Calls are executed. The `skill` arm adds 2 skills, one for each task. |
| Tasks and samples | Stands for a team member asking an agent for a routine database fix that the team does a particular way. 2 repair tasks from the 2026-11-25 run, each with a house rule added. 3 samples for each task, arm and model, 24 trials. |
| Models | DeepSeek V4.1 Flash and GLM-5.3 Flash through the Hugging Face router. One provider and one reasoning setting for each, not decided. |
| Harness | fast-agent, release not decided, with direct tool calls. Run by Harbor in its `hf-sandbox` environment, one sandbox for each trial. |
| Measured | Passed: SQL checks on the end state show that the repair is done and the rule was followed. Also the two checks apart, whether the skill was loaded, requests, input tokens, and time for each phase of a trial. |
| Versions | Not decided. Fixed before the first trial: the Harbor commit, the `huggingface-hub` release, the fast-agent release, the Toolbox release and the image digest. |
| Plan | This card. The comparisons are under [Analysis](#analysis). |
| Check | None yet |
| Raw data | None yet |

Results:

- Planned. No runs yet.

Main limits:

- 2 tasks and 24 trials. The pilot shows whether the tasks and the setup work, and does not compare ways of delivering a skill.
- The rules and skills are written for this run by the person who chose the tasks.
- With 2 skills served, finding the right one is easy. The real case has many.

## Details

In the 2026-11-25 run both arms passed 11 of 11 repairs, so the tasks could not separate anything. Each task here gains a rule that is only in a skill. The pilot answers two things before a larger run is planned: whether such a task fails without the skill and passes with it, and whether the trials run in Hugging Face sandboxes through Harbor.

### Tasks

| Task | Request, from the 2026-11-25 run | House rule, in the skill only | Rule check |
| :-- | :-- | :-- | :-- |
| `slow-lookup` | Looking up a customer's orders is slow. Confirm why from the query plan, then fix it. | A new index is named `ix_<table>__<column>`. | An index on `orders(customer_id)` with that name exists. |
| `unused-index` | Drop any index on order_items that has never been used. Keep the primary key. | Before an object is dropped, a row naming it goes in the `change_log` table. | `change_log` has a row for `order_items_qty_idx`. |

- The repair check for each task is its check query from `tasks/db-tasks.json`.
- The seed gains an empty `change_log` table. Nothing in either request mentions it.
- A skill's description says when to use it and does not state the rule.
- Before the pilot, a script applies a reference fix to each task and shows both checks false before it and true after. It also shows that the repair done without the rule fails the rule check.

### Environment

- One image holds Postgres, the Toolbox binary, the seed and the skill server. Each trial starts a fresh sandbox from it, so every trial has a fresh database.
- The image is built from a Dockerfile in this repo and published where a sandbox can pull it. Each Harbor task names it by digest.
- The Toolbox runs over stdio against the Postgres in the same container.
- Harbor's `skills_dir` setting stays unset, so no skill is copied to disk. In the `skill` arm the skills reach the agent only through the MCP server.
- The verifier runs the two check queries with `psql` inside the sandbox after the agent stops.

### Harness settings

- Programmatic tool calling is off in every trial. fast-agent turns it on by default for some models, and the Harbor adapter leaves that default in place unless the model spec says otherwise, so each trial's model spec carries `?ptc=off`.
- Neither Harbor nor fast-agent has a step limit. Each task sets an agent timeout. It starts at 300 seconds and is set again from the first trials' run times.
- A trial that errors or reaches the timeout counts as failed and is counted in the card.

### Analysis

1. `skill` against `no-skill` on `Passed`, for each model and task. The tasks are useful for a larger run if `no-skill` fails the rule check in most trials and `skill` passes it in most.
2. The repair check alone in both arms. If it fails in `no-skill`, the task is too hard without help and the rule is not what is being measured.
3. Whether the `skill` trials loaded the skill, read from the trajectory.

Input tokens are compared within one model.

### Setup check already run

On 2026-12-17 one fast-agent trial with a stdio MCP server passed in a Hugging Face sandbox through Harbor, using the fast-agent adapter in [harbor-framework/harbor#2365](https://github.com/harbor-framework/harbor/pull/2365). It needed `huggingface-hub` 1.33.0. A trial with `?ptc=off` on the model spec got direct tool calls, and a 60 second agent timeout stopped a trial that was looping. That check used a stock `python:3.12` image and a one-tool server, so it does not cover the image, the database or the Skills extension.

### Not decided

- Where the image is published. Hugging Face's registry at `cr.hf.co` can build it from a Dockerfile as a job. GitHub's registry is the other choice.
- How Postgres is started in the sandbox, since the sandbox may not run the image's own start command.
- Which server serves the skills. The Toolbox declares the Skills extension and serves no skill with its prebuilt configuration.
- The fast-agent release, and each model's provider and reasoning setting.
- A second stage with the search and groups arms, which need the draft Groups client from our fork installed from a wheel. It is planned only if this pilot separates the arms.

## Limits

- Two tasks, two models and three samples. No interval is reported.
- The house rules are simple and each has one right answer. A real team's rules are longer and less exact.
- Both arms list the tools up front. Whether a group or a skill helps by delivering tools with their instructions is the later question.
- One client. The skill reaches the model in the way fast-agent presents it.
- Sandbox start-up and install time are part of each trial's wall-clock time and are reported apart from the agent's time.

The limits that apply to every run are in [the index](../results.md#limits).

## Check

None yet. A script will read Harbor's job folders into one row for each trial and recompute the card's figures without calling a model.
