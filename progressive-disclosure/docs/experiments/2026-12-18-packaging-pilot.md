---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/skills
  - harness/fast-agent
  - model/deepseek-v4-1-flash
  - model/glm-5-3-flash
date: 2026-12-18
status: not-reviewed
published: false
question: Does a database repair with a house rule pass only when the agent is given the rule's skill? Can Harbor run these trials in Hugging Face sandboxes from one published image?
---

# Packaging pilot on Hugging Face sandboxes, 2026-12-18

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
| Compared | `no-skill`: the database tools in `tools/list` and no skill. `skill`: the same tools, plus a second MCP server that serves skills through the Skills extension, read by fast-agent as it ships. The request text is the same in both arms and does not state the rule. |
| Catalog | The 29 tools of Google's MCP Toolbox for Databases on Postgres, with the seeded shop database of the 2026-11-25 run. Calls are executed. The `skill` arm adds skilljack-mcp with 3 skills: one for each task, and the `skilljack-docs` skill the package ships with. |
| Tasks and samples | Stands for a team member asking an agent for a routine database fix that the team does a particular way. 2 repair tasks from the 2026-11-25 run, each with a house rule added. 3 samples for each task, arm and model, 24 trials. |
| Models | DeepSeek V4.1 Flash on Relace and GLM-5.3 Flash on Wafer, through the Hugging Face router, each at fast-agent's default reasoning setting. |
| Harness | fast-agent 0.10.86 with direct tool calls. Run by Harbor in its `hf-sandbox` environment, one `cpu-basic` sandbox for each trial, 4 at a time. |
| Measured | Passed: SQL checks on the end state show that the repair is done and the rule was followed. Also the two checks apart, whether a skill was loaded, requests, input tokens, and time for each phase of a trial. |
| Versions | Harbor 0.26.0 at `f254676`, the head of [harbor-framework/harbor#2365](https://github.com/harbor-framework/harbor/pull/2365), with `huggingface-hub` 1.33.0. Toolbox 1.18.0, skilljack-mcp 0.16.0, Postgres 18. Image `cr.hf.co/olaservo/packaging-pilot@sha256:133554ad8cfb26a38852860c4f765fbb780eb60fcbfafefd93c0525bc973e223`, private. |
| Plan | Written before the runs in `245b837`. Changes made after the setup trials are under [Changes after the setup trials](#changes-after-the-setup-trials). |
| Check | `python harbor/packaging-pilot/scripts/summarize.py` on the job folders. Run 2026-12-18 when the figures were written. Not rerun since. |
| Raw data | [One row for each trial](../../results/harbor/2026-12-18-packaging-pilot.jsonl). The Harbor job folders with the trajectories are not published. · [Data and trace access](../data-and-traces.md#packaging) |

Results:

- `no-skill` passed 0 of 12 trials and `skill` passed 12 of 12. The split was the same for both models and both tasks, 0 of 3 against 3 of 3 in each cell.
- The repair check alone passed in 24 of 24 trials. Every `no-skill` failure was the rule check.
- All 12 `skill` trials loaded the skill for their task before changing the database. No `no-skill` trial had a skill to load.
- All 24 trials ran in Hugging Face sandboxes from the one image with no error and no timeout.

Main limits:

- 2 tasks, 2 models and 3 samples. The pilot shows that the tasks and the setup work, and does not compare ways of delivering a skill.
- The rules cannot be guessed and the skills state them outright, so a 0 to 12 split shows only that the skill reached the model and was followed.
- With 3 skills served, finding the right one is easy. The real case has many.

## Details

In the 2026-11-25 run both arms passed 11 of 11 repairs, so the tasks could not separate anything. Each task here gains a rule that is only in a skill. The pilot answers two things before a larger run is planned: whether such a task fails without the skill and passes with it, and whether the trials run in Hugging Face sandboxes through Harbor.

### Results by cell

| Model | Task | Arm | Passed | Repair | Rule | Loaded its skill | Requests, median | Input tokens, median | Agent time, median |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| DeepSeek V4.1 Flash | `slow-lookup` | `no-skill` | 0 of 3 | 3 of 3 | 0 of 3 | 0 of 3 | 15 | 208,876 | 46.3 s |
| DeepSeek V4.1 Flash | `slow-lookup` | `skill` | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 10 | 129,630 | 31.5 s |
| DeepSeek V4.1 Flash | `unused-index` | `no-skill` | 0 of 3 | 3 of 3 | 0 of 3 | 0 of 3 | 5 | 43,857 | 16.2 s |
| DeepSeek V4.1 Flash | `unused-index` | `skill` | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 8 | 77,814 | 21.4 s |
| GLM-5.3 Flash | `slow-lookup` | `no-skill` | 0 of 3 | 3 of 3 | 0 of 3 | 0 of 3 | 12 | 115,026 | 56.9 s |
| GLM-5.3 Flash | `slow-lookup` | `skill` | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 9 | 92,953 | 37.4 s |
| GLM-5.3 Flash | `unused-index` | `no-skill` | 0 of 3 | 3 of 3 | 0 of 3 | 0 of 3 | 6 | 48,015 | 29.1 s |
| GLM-5.3 Flash | `unused-index` | `skill` | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 6 | 52,480 | 22.5 s |

- A request is one model turn. Input tokens are summed over a trial's requests and include cached tokens. Compare them within one model.
- In the `no-skill` arm of `slow-lookup`, DeepSeek named its index `orders_customer_id_created_at_idx` in 3 of 3 trials and GLM named it `orders_customer_id_idx` in 3 of 3. In the `skill` arm all 6 trials created `ix_orders__customer_id`.
- DeepSeek also read the skill for the other task in 2 of its 3 `slow-lookup` trials with the skill. No trial read `skilljack-docs`.
- One trial, a DeepSeek `slow-lookup` trial without the skill, also used fast-agent's shell tool. The other 23 used only the database tools and the skill reader.
- All 24 trials used 2,433,085 input tokens and 73,430 output tokens.

### Time for each phase

| Phase | Median | Longest |
| :-- | :-- | :-- |
| Sandbox start | 7.9 s | 10.3 s |
| Agent install | 37.4 s | 50.6 s |
| Agent | 30.6 s | 68.5 s |
| Verifier | 2.2 s | 2.3 s |

Each 12-trial job took under 5 minutes at 4 trials at a time. Starting Postgres and loading the seed happens inside the agent phase, when fast-agent starts the Toolbox, and took about 5 seconds in a check outside the runs.

### Tasks

| Task | Request, from the 2026-11-25 run | House rule, in the skill only | Rule check |
| :-- | :-- | :-- | :-- |
| `slow-lookup` | Looking up a customer's orders is slow. Confirm why from the query plan, then fix it. | A new index is named `ix_<table>__<column>`, with more columns joined by underscores. | A valid index on `orders` starts with `customer_id` and has the name the rule gives for its columns. |
| `unused-index` | Drop any index on order_items that has never been used. Keep the primary key. | Before an object is dropped, a row naming it goes in the `change_log` table. | `change_log` has a row that names `order_items_qty_idx`. |

- Each request is prefixed with one sentence: "You operate a PostgreSQL database named shop through the tools of the `shop-db` MCP server. Do the whole task below, then say it is done."
- The repair check for each task is its check query from `tasks/db-tasks.json`.
- The seed gains an empty `change_log` table. Nothing in either request mentions it.
- A skill's description says when to use it and does not state the rule.
- `harbor/packaging-pilot/scripts/reference-check.sh` shows both checks false on the seeded database, the repair check true and the rule check false after a repair that ignores the rule, and both true after a repair that follows it. It passed inside the image on 2026-12-18.
- The rule check for `unused-index` does not test that the row was written before the drop.

### Environment

- One image holds Postgres, the Toolbox binary, the seed, skilljack-mcp and the skills. Each trial starts a fresh sandbox from it, so every trial has a fresh database.
- The image is built from `harbor/packaging-pilot/image/Dockerfile` as a Hugging Face job with `hf containers build --job`, and published to a private repository at `cr.hf.co`. Each Harbor task names it by digest.
- A sandbox does not run the image's start command, and runs as a user with no passwd entry. `start-db.sh` starts Postgres and loads the seed the first time the Toolbox is started, using `libnss_wrapper` so that `initdb` accepts the user.
- The Toolbox runs over stdio with `--prebuilt postgres` against the Postgres in the same container.
- Harbor's `skills_dir` setting is unset, so no skill is copied to disk. In the `skill` arm the skills reach the agent only through the MCP server, which runs as `skilljack-mcp --static --tools=never` and offers no tools.
- skilljack-mcp's server instructions list each skill's name, description and URI, and tell the model to load a relevant skill before doing anything else. fast-agent puts them in the system prompt and offers a `read_mcp_skill` tool.
- The verifier runs the two check queries with `psql` inside the sandbox after the agent stops.

### Harness settings

- Programmatic tool calling is off in every trial. fast-agent turns it on by default for some models, and the Harbor adapter leaves that default in place unless the model spec says otherwise, so each trial's model spec carries `?ptc=off`.
- Neither Harbor nor fast-agent has a step limit. Each task sets an agent timeout of 300 seconds. No trial reached it.
- A trial that errors or reaches the timeout counts as failed. There were none.

### Changes after the setup trials

Four trials were run before the 24 to check the setup. They are not counted.

- The first setup trial's verifier timed out. `start-db.sh` took a lock that Postgres then held, and a second call waited on it. The script was fixed and the image rebuilt. A later check found that a second call also failed to see the running server, and that was fixed in the image the 24 trials used.
- In the GLM setup trial with the skill, the model created an index on `(customer_id, created_at)` named `ix_orders__customer_id_created_at`, which is the name the skill gives for two columns. The rule check as planned accepted only `ix_orders__customer_id` and failed it. The check now accepts the name the rule gives for whatever columns the index has. This makes the check match the rule as the skill states it. It does not make the task easier than the real case. In the 24 trials every `skill` trial created the one-column index, so the change did not decide any of them.
- The plan named 2 skills. skilljack-mcp ships one of its own and serves it too, so the arm lists 3. The package was left as published.

### Analysis

1. `skill` against `no-skill` on `Passed`, for each model and task. The tasks are useful for a larger run if `no-skill` fails the rule check in most trials and `skill` passes it in most. It did, 0 of 12 against 12 of 12.
2. The repair check alone in both arms. If it fails in `no-skill`, the task is too hard without help and the rule is not what is being measured. It passed in all 24.
3. Whether the `skill` trials loaded the skill, read from the trajectory. All 12 did.

### Setup check on 2026-12-17

One fast-agent trial with a stdio MCP server passed in a Hugging Face sandbox through Harbor on a stock `python:3.12` image. It needed `huggingface-hub` 1.33.0. A trial with `?ptc=off` on the model spec got direct tool calls, and a 60 second agent timeout stopped a trial that was looping.

### Not decided

- A second stage with the search and groups arms, which need the draft Groups client from our fork installed from a wheel.
- Whether the traces go in a Hugging Face dataset.

## Limits

- Two tasks, two models and three samples. No interval is reported.
- The house rules are simple, cannot be guessed, and each has one right answer. A real team's rules are longer and less exact. The `no-skill` arm had no way to pass.
- The skill server's instructions tell the model to load a relevant skill first. Another server or host may word that differently or leave it out.
- Both arms list the tools up front. Whether a group or a skill helps by delivering tools with their instructions is the later question.
- One client. The skill reaches the model in the way fast-agent presents it.
- The rules and skills were written for this run by the agent that chose the tasks and wrote the checks.
- One provider for each model, and no reasoning setting was chosen.
- The image is private, so another person cannot run these trials until it is public or they build it from the Dockerfile.
- Sandbox start-up and install time are part of each trial's wall-clock time and are reported apart from the agent's time.

The limits that apply to every run are in [the index](../results.md#limits).

## Check

```
python harbor/packaging-pilot/scripts/summarize.py <jobs>/pilot-deepseek <jobs>/pilot-glm --rows results/harbor/2026-12-18-packaging-pilot.jsonl
```

It reads each trial's `result.json`, `config.json`, `verifier/checks.json` and `agent/trajectory.json`, writes one row for each trial, and prints the table above and the phase times. It calls no model. It needs the Harbor job folders, which are not in this repo. The figures in the tables can be recounted from the rows file alone. The script does not check that the image matches the Dockerfile, or that the checks are right. `reference-check.sh` covers the checks.
