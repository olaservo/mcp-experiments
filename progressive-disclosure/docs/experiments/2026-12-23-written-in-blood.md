---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/groups
  - extension/skills
  - harness/fast-agent
  - model/deepseek-v4-1-flash
date: 2026-12-23
status: planned
question: When an agent has to write a program in a language it has never seen, does it find the manual pages it needs as well through skills or a search tool as through groups?
---

# Written in Blood: manuals for a language the model has not seen, 2026-12-23

[All experiments](../results.md) · [Terms](../terms.md) · replaces [Many skills](2026-12-14-many-skills.md)

## What was tested

```mermaid
flowchart TD
    setup["A developer asks an agent for a small program in Blood, a language released this month, and connects the documentation of twelve new products."]
    setup --> skills["Each manual is a skill, listed as fast-agent ships it"] --> measure["Compile the program and run hidden tests. Record which pages were read, requests and input tokens."]
    setup --> groups["Manuals in groups by product and then by the vendor's own areas"] --> measure
    setup --> search["A documentation server with a search tool and a page tool"] --> measure
    class skills baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Context | Informs how groups and Skills over MCP should relate, in the working group's [positioning document](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/22) |
| Question | When an agent has to write a program in a language it has never seen, does it find the manual pages it needs as well through skills or a search tool as through groups? |
| Compared | `skills`: the Skills extension, as fast-agent ships it, with one skill for each manual. `groups`: a group for each product, and for Blood a group for each area its authors use, with the pages as resources. `search`: a server with a search tool and a tool that returns a page. The same pages and the same one-line descriptions in every arm. Also `no-manuals` and `given`, where the pages a task needs are in the prompt. |
| Catalog | The user documentation of 12 products: Blood v0.0.20 with its guides, its skill, 88 packages and their public signatures, and Thermite, Tear, Rune, Hex, Pi Roam, Chord, Pi Durable, psh, djs, Absurd and dquickts. Each is pinned to a commit. |
| Tasks and samples | The use case is a developer whose agent has to use something newer than the model, with the vendor's documentation connected over MCP. 16 requests for a small Blood program: 8 need one package, 4 need two, 3 have a trap that a manual page explains, 1 needs neither. The request never names a package. Samples not decided. |
| Models | DeepSeek V4.1 Flash first. Provider, reasoning setting and other models not decided. |
| Harness | fast-agent v0.11.3 with the draft Groups client from our fork, in the container kit |
| Measured | Passed: the program compiles and every hidden test passes. Also whether it compiled, whether the needed pages were read, other pages read, requests and input tokens. |
| Versions | Blood v0.0.20 (`aca318d`) and fast-agent `a85045e46`. The rest are fixed before the pilot. |
| Plan | This card. The comparisons are under [Analysis](#analysis). No predictions yet. |
| Check | None yet |
| Raw data | None yet |

Results:

- Planned. No runs yet.

Main limits:

- The agent cannot compile. A developer's agent usually can, and would fix errors and try again.
- We write the tasks. The manuals, their descriptions and their areas are the vendors'.
- One language. The other products' manuals are there to be told apart, and no task needs them.

## Details

### Manuals

- Blood's repository was created on 2026-12-12. Its authors sort its packages into ten areas in [`pkg/README.md`](https://github.com/anomalyco/blood/blob/v0.0.20/pkg/README.md), with one line on each package. Those areas are the groups, and those lines are the descriptions in every arm.
- A package has two pages: its README, and its public signatures from the file that Blood publishes with each release. Some READMEs do not show how to create the type they describe, so the README alone is not enough.
- From the other products only pages for users are served: READMEs, guides, tutorials and skills. Design notes, decisions, change logs and plans are left out.
- Thorn has no licence, and Inkling and Elanor have none either, so they are not served.
- Several products do similar things. Pi Durable, Absurd, djs and dquickts all pause work and resume it.
- The model may know the older products. Absurd is from October 2025 and Hex from July 2026.

### Arms

- fast-agent [lists](https://github.com/evalstate/fast-agent/blob/v0.11.3/src/fast_agent/skills/mcp_prompt.py) at most 50 skills for each server, sorted by name, and cuts a description to 240 characters. There are about 100 manuals, so about half are not in the prompt, and the model has to ask for the rest. In `groups` the client shows every top-level group.
- `search` stands for how vendors serve documentation over MCP today. It is an ordinary server tool and in neither extension. Whether to keep this arm, and which published server to copy its search from, is not decided.
- Tools are called directly, which is fast-agent's default for this model.
- fast-agent cuts a resource at 4,000 characters by default. The limit is turned off, because most package READMEs are longer and the skill reader has a higher limit of its own.

### Tasks

- A separate model writes the tasks from Blood's source and is not told what is compared. It starts from what Blood's authors test, and takes expected values from there or from a public standard.
- The agent hands in one file. The scorer adds the packages it uses to the manifest, compiles it and runs the tests, in a container with no network.
- Each task has a reference program that passes, and two or three wrong programs that fail, such as the version written by hand without the package.
- The compiler prints Blood's guides, so an agent that could run it would not need the served ones. That is why the agent does not have it. This makes the task harder than the real case.

### Before the pilot

1. Every task once with `no-manuals`. A task that passes is replaced.
2. Every task once with `given`. If few of them compile, the search for pages is not what limits the result. The agent then gets the compiler's errors back as a message, as a developer would paste them, for a fixed number of rounds.
3. A pilot of the three arms on a few tasks, to check the arms and count tokens.

Each step is paid and needs approval.

### Analysis

The unit is the task. Differences are paired by task, with 95% intervals from resampling tasks. The main outcome is `Passed` on the 15 tasks that need a page beyond the language guide.

1. `groups` against `skills`.
2. `groups` against `search`.

Reported as secondary: whether the needed pages were read, whether the needed skill was among the 50 listed, and input tokens.

What would count against groups: `skills` or `search` passes as many tasks, or groups finds the pages more often and passes no more.

### Follow-up, not part of this run

A decision model such as [Jev](https://docs.typesafe.ai/concepts/system-one) reads the request and picks the product and then the page. No client we know of ships that.

## Limits

- The limits above.
- 16 tasks. A small difference between arms will not be shown.
- At 100 manuals, a difference between `skills` and `groups` can come from the client's limit of 50 and not from the extension.
- Blood is pre-alpha and changes daily. The run holds for v0.0.20.

## Check

None yet.
