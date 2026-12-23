---
card_format: 1
tags:
  - experiment-card
  - topic/client-behavior
  - extension/groups
  - harness/claude-code
  - model/opus-5-5
  - model/sonnet-5-5
  - model/haiku-5-5
date: 2026-11-08
status: not-reviewed
published: false
question: Does an agent finish the task, and how many input tokens does it use?
---

# Task completion through a real client

[All experiments](../results.md) · [Terms](../terms.md)

## What was tested

```mermaid
flowchart TD
    setup["Give Claude Code the same 20 requests with the product names omitted."]
    setup --> groups["The mod lists 13 groups and 5 skills, opened tools load through tool search"] --> measure["Grade the first step and completion from the calls. Count turns, time and input tokens."]
    setup --> flat_toolsearch["The flat server behind Claude Code's tool search, the mod supplying the skill list"] --> measure
    setup --> flat_all_schemas["The flat server with tool search off, every tool schema in the prompt"] --> measure
```

## Card

| | |
| :-- | :-- |
| Topic | Client behavior |
| Question | Does an agent finish the task, and how many input tokens does it use? |
| Compared | Each condition is a headless Claude Code session (`claude -p`) with its built-in file and shell tools off ([conditions](../terms.md#claude-code-conditions)). Groups (`groups`): this repo's Claude Code plugin (the mod) against the as-generated groups server (`opt2`), which lists 13 groups and 5 skills. An opened group's tools are deferred behind Claude Code's tool search, which loads a schema when the model searches for it. Flat with tool search (`flat-toolsearch`): the flat server's tools behind that tool search, with the mod supplying the skill list. All schemas (`flat-all-schemas`): the same with tool search off, so every schema is in the prompt. |
| Catalog | Subset: 237 tools from 10 products of Cloudflare's API MCP server, plus five Cloudflare skills, on this repo's deployed Workers. Counts here say 238 because the servers also listed a `demo_info` tool. Calls are dry runs, never sent to Cloudflare. |
| Tasks and samples | The 20 v2 selection tasks, which do not name the product, reworded with concrete names, 1 session each, 180 sessions on 2026-11-08, no errors |
| Models | Claude Sonnet, Haiku and Opus 5.5 at default effort |
| Harness | Headless Claude Code 2.1.319, with this repo's mod |
| Measured | Done (a per-task rubric over the calls made), first step (whether the first group, skill or tool fits the task), median turns, median wall time, input tokens, share from cache |
| Versions | Code and results first committed in `fcf93c4`. |
| Plan | `drafts/traces-followup-plan-2026-11-08.md` set the conditions, models, session count and rubrics. It is in `fcf93c4`, committed after the runs, and was removed in `0d30f50`. |
| Check | `npm run trace:score -- --label traces-public` scores the redacted sessions. Rerun on 2026-12-07: the card's figures reproduce. |
| Raw data | [`results/traces/`](../results-files.md#resultstraces), `traces-public/` |

Results:

- Sonnet and Opus completed every task under every condition. Haiku missed 4, 2 and 1 in `groups`, `flat-toolsearch` and `flat-all-schemas`.
- Groups took a median 5 turns against 3 or 4, and 3 to 4 seconds more wall time per task.
- Input tokens per model: 2.32M to 2.37M for groups, 1.96M to 2.22M for tool search, 16.5M to 18.4M with all schemas, 97% of it from cache.

Main limits:

- The tasks need one or two tools each and ran only on the 238-tool subset. Multi-tool workflows are not tested.
- One model family on one host, 20 tasks, one sample each. The sessions load this machine's user-level Claude Code plugins and hooks.
- The mod inlines the SKILL.md on group open, never fetches it through the Skills extension (`skills/get`) and checks no file digests.

## Details

The selection trial asks a model where it would look. This run has an agent do the task. `scripts/trace-run.ts` runs each of the 20 tasks (`scripts/trace-tasks.ts`, the v2 set reworded with concrete names: account `demo`, bucket `demo-uploads`, a Durable Object class to review) as a headless Claude Code session, `claude -p` with the built-in file and shell tools disallowed, under three conditions:

| Condition | What the model has |
| :-- | :-- |
| `groups` | `mods/groups` against the opt2 Worker: `list_groups`, `open_group`, `read_skill`, a system-prompt section listing the 13 groups and 5 skills, scoped tools registered as deferred on open. No MCP server connected. |
| `flat-toolsearch` | The flat Worker as an MCP server, its 238 tools behind Claude Code's own tool search (the host's default for MCP tools), plus the mod against the same Worker for the skill index and `read_skill`. |
| `flat-all-schemas` | The same, with `ENABLE_TOOL_SEARCH=false` so all 238 schemas sit in the prompt up front, about 305k tokens as the provider renders them. |

Three models, Claude Sonnet, Haiku and Opus 5.5 at default effort, one session per task, 180 sessions on 2026-11-08, no errors. `scripts/trace-score.ts` reads the session files: "done" is a per-task rubric over the calls made (the right tool with the right arguments, or the right skill loaded and the answer showing it), "first step" is whether the first group opened, skill read or tool called fits the task, as in the selection trial. Token counts are the provider's, summed over turns, cache reads included. Full table with every call: `results/traces/traces-public/summary.md`.

| Condition | Model | Done | First step | Median turns | Median wall s | Input tokens | From cache |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| groups | Sonnet 5.5 | 20/20 | 20/20 | 5 | 16 | 2.37M | 92% |
| groups | Haiku 5.5 | 16/20 | 17/20 | 5 | 16 | 2.36M | 88% |
| groups | Opus 5.5 | 20/20 | 20/20 | 5 | 19 | 2.32M | 90% |
| flat-toolsearch | Sonnet 5.5 | 20/20 | 18/20 | 3 | 13 | 1.96M | 83% |
| flat-toolsearch | Haiku 5.5 | 18/20 | 19/20 | 4 | 13 | 2.15M | 84% |
| flat-toolsearch | Opus 5.5 | 20/20 | 20/20 | 4 | 16 | 2.22M | 84% |
| flat-all-schemas | Sonnet 5.5 | 20/20 | 19/20 | 3 | 12 | 16.5M | 97% |
| flat-all-schemas | Haiku 5.5 | 19/20 | 20/20 | 3 | 13 | 16.6M | 97% |
| flat-all-schemas | Opus 5.5 | 20/20 | 20/20 | 3 | 15 | 18.4M | 97% |

- Sonnet and Opus completed every task under every condition. Haiku missed 4, 2 and 1. Its groups-mode misses are answers given without opening a group or reading a skill (the class review, the nightly schedule, the fetch-handler question) and one attempt to use the disallowed Bash tool. One of its two `flat-toolsearch` misses is a session that also called the host's `Workflow` tool.
- Groups took more turns. Opening a group is a round trip, and the nested toolset groups often cost two (`turnstile-api`, then `turnstile-widgets`): median 5 turns against 3 or 4, and 3 to 4 seconds more wall time per task. The second open comes from this demo's tree. `productToolsets()` in `src/catalog.ts` gives a product group only the tools at the product's root path, and 5 of the 10 subset products (Turnstile, Durable Objects, KV, R2, containers) have none there, so the parent holds only child groups. The SEP says servers SHOULD keep hierarchies shallow and that groups pay disclosure once. The second round runs a one-level tree.
- Loading every schema up front reads seven to eight times the input tokens of groups. The 305k-token prefix is written once per model and read from cache on every turn of every session, 97% of all input. Groups read 2.32M to 2.37M input tokens per model and the host's tool search 1.96M to 2.22M. More of the groups arm's input came from cache, 88% to 92% against 83% to 84%.
- On this catalog, the host's tool search does for the flat server what groups do: same completion, a nearby token band, one fewer turn. `register.ts` registers scoped tools with `isDeferred` true by default, so they load through ToolSearch after each `open_group`, 19 to 21 calls per model against 16 to 19. Five of those calls, four of them Haiku's, searched for host tools such as `Read`. The run shows groups composed with host tool search. The second round tests a client without it. Groups add the bundle: instructions and a skill delivered with the tools.
- The mod does not use the Skills extension. `open_group` reads the listed SKILL.md with `resources/read` and inlines it in the tool result. It never calls `skills/get` and checks no digests. The run does not exercise #22's interop rules 1 and 2 or Example 3's steps 3 and 4, and it loads the skill on group open, which the SEP says a group fetch does not do. The `skills/get` and digest checks in this repository are in `scripts/compare.ts`.
- Three tasks depend on data a dry-run server never returns. `push-build` needs a file the session cannot read, `purge-sessions` needs the key names a list would return, `instances-with-data` needs namespace ids. Every session said why it stopped, and every one started toward the task except Haiku's two missed `instances-with-data` sessions. On `push-build`, Sonnet uploaded a placeholder bundle in two of its three sessions, Haiku in one, and Opus in one or two, depending on whether a call that sent the file's name as its content counts. On `purge-sessions`, all three Sonnet sessions and two Opus sessions filled a bulk delete with made-up key names, and the other Opus session refused to. The rubrics accept the first step for these three.
- Prefix sizes, from the session usage: about 21k tokens on the first request for groups (Claude Code's system prompt, the mod's section and three helper tools), about 25k for tool search (the 238 tools as deferred names), about 305k with all schemas up front. In groups mode, the request after an open wrote a median 0.5k tokens to the cache, and the request after the ToolSearch call that loaded the group's tools a median 1.5k. The rest was read from cache. A session grew by a median 3.8k tokens from its first request to its last. With tool search off, a registration rewrites the prefix.
- The headless sessions load the user-level Claude Code plugins and hooks of this machine, the same overhead in every arm. One model family on one host, 20 tasks, one sample each. The `flat-toolsearch` arm is Claude Code's tool search; another host's would differ.

Raw session files are not committed: they embed the full system prompt and account ids. `scripts/trace-redact.ts` keeps the `user` and `assistant` rows, strips paths and ids, and refuses to write anything key-shaped. The result is `results/traces/traces-public/`, 180 files with the scrubbed index and its own README, which `npm run trace:score -- --label traces-public` re-scores. The same folder is attached as a zip to the release `traces-2026-11-08`.

## Limits

- The completion tasks need one or two tools each and ran only on the 238-tool subset. The SEP's case against tool search is about multi-tool workflows, which this run does not test.

The limits that apply to every run are in [the index](../results.md#limits).

## Check

`npm run trace:score -- --label traces-public` scores the redacted sessions. Files in [`results/traces/`](../results-files.md#resultstraces).
