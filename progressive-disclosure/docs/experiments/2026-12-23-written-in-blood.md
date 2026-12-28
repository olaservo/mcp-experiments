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
date: 2026-12-23
status: not-reviewed
question: With many servers connected, does an agent writing a program in a language it has never seen find the manual pages it needs as well through skills or search tools as through groups?
---

# Written in Blood: manuals for a language the model has not seen, 2026-12-23

[All experiments](../results.md) · [Terms](../terms.md) · replaces [Many skills](2026-12-14-many-skills.md)

## What was tested

```mermaid
flowchart TD
    setup["A developer with more than 30 MCP servers connected asks an agent for a small program in Blood, a language released this month."]
    setup --> skills["Each manual is a skill, listed as fast-agent ships it"] --> measure["Compile the program and run hidden tests. Record which pages were read, requests and input tokens."]
    setup --> groups["Each vendor's manuals in groups, by the vendor's own areas"] --> measure
    setup --> search["Each vendor's server has a search tool and a page tool"] --> measure
    class skills baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Context | Informs how groups and Skills over MCP should relate, in the working group's [positioning document](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/22) |
| Question | With many servers connected, does an agent writing a program in a language it has never seen find the manual pages it needs as well through skills or search tools as through groups? |
| Compared | `skills`: the Skills extension, as fast-agent ships it, with one skill for each manual. `groups`: each vendor's manuals in groups, for Blood one group for each area its authors use, with the pages as resources. `search`: each vendor's server has a search tool and a tool that returns a page. The pages are the same in every arm. `compiler`: no documentation servers, with a shell, the `blood` program and Blood's packages on disk. Each arm runs crowded, with every server, and with Blood's server alone (`-alone`). Blood's own list of its packages is taken out of two pages, except in a small `-as-shipped` cell. Also `no-manuals` and `given`, where the pages a task needs are in the prompt. |
| Catalog | Crowded: 12 documentation servers, one for each product, and 20 published servers with 463 tools. The products are Blood v0.0.20 with its guides, its skill, its packages and their public signatures, and Thermite, Tear, Rune, Hex, Pi Roam, Chord, Pi Durable, psh, djs, Absurd and dquickts. Each is pinned to a commit. The 463 tools are those of the [open requests run](2026-12-23-open-requests-search-and-groups.md). |
| Tasks and samples | The use case is a developer whose agent has to use something newer than the model, with the vendor's documentation connected over MCP. 16 requests for a small Blood program: 8 need one package, 4 need two, 3 have a trap that a manual page explains, 1 needs neither. The request never names a package. Whether to add tasks that do not name the product is [not decided](#not-decided). Samples not decided. |
| Models | DeepSeek V4.1 Flash on pearl-research at low effort, and GLM 5.4 on primeintellect at high effort |
| Harness | fast-agent v0.11.3 with the draft Groups client from our fork, in the container kit |
| Measured | Passed: the program compiles and every hidden test passes. Also whether it compiled, whether the needed pages were read, other pages read, requests and input tokens. |
| Versions | Blood v0.0.20 (`aca318d`) and fast-agent `a85045e46`. The rest are fixed before the pilot. |
| Plan | This card. The comparisons are under [Analysis](#analysis). No predictions yet. |
| Check | The pilot's results, by a model that had not seen the experiment. See [Check](#check) |
| Raw data | [Before the pilot](../../results/written-in-blood/before-pilot.json) · [Pilot](../../results/written-in-blood/pilot.jsonl) · [Programs at the cap](../../results/written-in-blood/pilot-left-at-cap.jsonl) · [Data and trace access](../data-and-traces.md#manuals) |

Results:

- Pilot, one sample, four tasks on DeepSeek V4.1 Flash and two of them on GLM 5.4 ([rows](../../results/written-in-blood/pilot.jsonl)). Passed, and the package tasks where the trial opened a page of every package the reference program uses:

| Arm | DeepSeek passed | Opened the packages' pages | Input tokens, median | GLM passed | Input tokens, both trials |
| :-- | --: | --: | --: | --: | --: |
| `skills-many` | 3/4 | 3/3 | 1,018,578 | 2/2 | 672,726 and 658,479 |
| `groups-many` | 4/4 | 1/3 | 805,181 | 2/2 | 536,767 and 595,384 |
| `search-many` | 4/4 | 3/3 | 862,688 | 2/2 | 750,779 and 307,753 |
| `compiler-many` | 3/4 | | 939,013 | 1/2 | 4,097,768 and 672,523 |
| `skills-alone` | 3/4 | 3/3 | 507,654 | | |
| `groups-alone` | 4/4 | 1/3 | 703,550 | | |
| `search-alone` | 3/4 | 1/3 | 774,619 | | |
| `compiler-alone` | 4/4 | | 861,490 | | |
| `given` | 3/4 | | 42,875 | | |
| `no-manuals` | 0/4 | | 11,040 | | |

- With `no-manuals` no program compiled. In every other arm 3 or 4 of 4 DeepSeek trials passed, so the pilot does not separate the arms that have them.
- On `address-owners` and `category-totals`, 11 of 12 programs from the skills, groups and search arms use none of Blood's packages, also where the agent had read the package's page. All 4 `compiler` programs and both `given` programs use them. Only the `compiler` request says that Blood's packages are there. In at least 6 of the 11 the agent's reasoning says that a package may not be available or that one file cannot declare it. In others the agent never found the package. On `message-rules`, which is hard to do by hand, all of them used the packages. The request has to say in every arm that they are available before a larger run.
- No counted trial opened a page of another product or called another server. Every request names Blood.
- Both `compiler-many` failures are on `message-rules`, one on each model. Each agent was still testing its program when it reached 64 calls and gave no answer. The program DeepSeek left passes the 5 hidden tests, and the one GLM 5.4 left fails 4 of them ([programs and scores](../../results/written-in-blood/pilot-left-at-cap.jsonl)). Both trials are counted as failed.
- The run stops here, as a pilot. A larger run needs requests that say the packages are available, tasks that cannot be done without one, and tasks that do not name Blood.
- Two of the four failures in `skills`, `search` and `given` are the trap in `name-votes`, a program that is right and too slow on names made to collide.
- Before the pilot, each task ran once on three models with no tools and up to three rounds of compiler errors. On DeepSeek V4.1 Flash 1/16 passed with `no-manuals` and 14/16 with `given`. On GLM 5.4 and Qwen4 35B it was 0/16 and 8/16, all at low effort. GLM 5.4 at high effort passed 1/16 with `no-manuals` and 15/16 with `given` ([rows](../../results/written-in-blood/before-pilot.json)).

Main limits:

- The agent cannot compile, and Blood's own package list is taken out of the manuals. Both make the task harder than the real case.
- We write the tasks, and the descriptions of the groups. The manuals, the areas and the one-line package descriptions are the vendors'.
- Every request names Blood, so the other servers are clutter. No task tests choosing between products.

## Details

### Manuals

- Blood's repository opened on 2026-12-12 as a placeholder. Its source and documentation arrived with v0.0.19 on 2026-12-22.
- Its authors sort its packages into ten areas in [`pkg/README.md`](https://github.com/anomalyco/blood/blob/v0.0.20/pkg/README.md), with one line on each. Those areas are the groups, and those lines describe the packages in every arm. The areas are bare headings, and the Groups draft requires a description for a group, so we write those ten. The guides, the skill and the standard library belong to none of the ten, and get a group for the language, also described by us. Descriptions of the other products' groups are ours too where the vendor has none.
- `pkg/` has 87 package folders. The list names 112 packages, because some hold others, such as `sql.sqlite`. A nested package is served with the folder it is in, and its line is added to that folder's line.
- A package has its README and its public signatures, cut by package from the file that Blood publishes with each release. That file calls itself an index and not a reference. It is needed because some READMEs do not show how to create the type they describe. The standard library's signatures are cut by module, and some modules are still longer than the client prints at once.
- Blood's skill still says that it matches v0.0.19.
- Blood's own guide to packages and its skill both list the packages. The guide has the one-line descriptions too. An agent that opens either one has the whole list without using groups, skills or search, and the arms would no longer differ. Both lists are taken out in the main cells, which makes the task harder than the real case. A small `-as-shipped` cell in each arm keeps them, to show how much that matters.
- From the other products only pages for users are served: READMEs, guides, tutorials and skills. Design notes, decisions, change logs and plans are left out.
- Thorn, Inkling and Elanor have no licence that GitHub finds, so they are not served. The licence notices of the others are kept.
- Several products do similar things. Pi Durable, Absurd, djs and dquickts all pause work and resume it.
- The model may know some of the products. Absurd's repository is from October 2025 and Hex's from July 2026, and dquickts is a fork of the much older QuickJS.

### Arms

- The arms differ in more than the way of finding pages:

| | `skills` | `groups` | `search` |
| :-- | :-- | :-- | :-- |
| In the prompt from the start | Names and descriptions of up to 50 skills for each server, and at most 24,576 bytes for all servers | Names and descriptions of every server's top-level groups | `-alone`: two tools. Crowded: only the server's name and its number of functions |
| Calls to a package page | 1 if listed, 2 if not | 2 | `-alone`: 2. Crowded: 3 |
| Added by the client to a page | A notice of about 1 KB | Nothing | Nothing |

- fast-agent [lists](https://github.com/evalstate/fast-agent/blob/v0.11.3/src/fast_agent/skills/mcp_prompt.py) at most 50 skills for each server, sorted by name, and tells the model how to ask for the rest. Blood has more than 50, so the first letter of a package's name decides whether it is listed. The tasks are split between listed and unlisted packages, and the split is a main result.
- The skill list has one limit for all servers together, filled in order of server name. Blood comes second, so its 50 fit. The products at the end of the alphabet have no skill listed, only a line that says how many there are. No skills on other subjects are added, since the list is already over the limit.
- Of the 12 package tasks, 4 need only packages that `skills` lists (`csv` with `decimal`, `color`, `graph`, `jsonrpc`). The other 8 need packages it does not list.
- When the definitions of a run's tools pass 32,768 bytes, fast-agent hides them all behind its own function search. The 463 tools do that. The tools for groups, skills and resources are built in and stay visible, so in the crowded setup only `search` needs an extra call to find its tools. That is this client's behaviour and is left as shipped. `search-alone` shows the arm without it.
- Crowding therefore changes two things together: the clutter, and whether function search is on.
- Some of the 20 servers have documentation or skill tools of their own, such as those of AWS, Microsoft, Neon and Twilio. They compete most with `search`. Calls to them are recorded.
- Skill names allow no underscore, so `tree_sitter` is `tree-sitter`, in every arm.
- fast-agent leaves out a skill with two files whose names differ only by case, and does not tell the model. The standard library has such pairs, `json` and `Json`, so its pages have lower-case names in every arm and each pair is one page.
- Tools are called from code, which is fast-agent's default for this model since v0.11.0. Every arm sets it explicitly.
- fast-agent cuts a resource at 4,000 characters and what the code prints at 16,000 bytes. The first limit is turned off, since most package READMEs are longer. The second is the same in every arm. `read_mcp_skill` returns 131,072 bytes at a time unless the model asks for more. Two pages are longer, the signatures of `ui` and `http`, and no task needs them. The scripted trials open the longest page in each arm.
- The tool that reads resources also adds a tool for slash commands, so both are on in every arm.
- `search` stands for how vendors serve documentation over MCP today. It is an ordinary server tool and in neither extension. Its tools are `search_docs` and `get_page`, and it ranks pages by BM25 over their title, description and text. They are not copied from one published server.
- `-alone` shows what the crowding changes. Without it, a failure could come from Blood being hard.

### Tasks

- A separate model writes the tasks from Blood's source and is not told what is compared. It starts from what Blood's authors test, and takes expected values from there or from a public standard.
- The agent hands in one file. The scorer removes the program's own tests, adds the packages it uses to the manifest, compiles it and runs the hidden tests, in a container with no network. A pass means that exactly the hidden tests ran and passed. Refused by the compiler, failed, timed out and a wrong number of tests are recorded apart.
- Packages that need capabilities or native libraries are not used in tasks, because the scorer grants neither.
- A program written by hand that passes the tests is a pass, so `Passed` does not show that a manual was found. The pages read are recorded for that.
- Each task has a reference program that passes, and two or three wrong programs that fail, such as the version written by hand without the package.
- The `blood` program prints Blood's guides, including the list of packages, and its release has Blood's skill in it. An agent that can run it does not need the arms to find those. So in `skills`, `groups` and `search` the agent gets only the compiler's errors, as messages, the same way in each. This makes the task harder than the real case.
- A fourth arm, `compiler`, is the real case without documentation servers: the client's own shell, the `blood` program as released, and Blood's packages on disk with their READMEs. It differs from the other three in more than the way of finding pages, since the agent can also search files and run programs. It starts with a package made by `blood new`. Blood's packages are in Blood's own cache, and the request says to add them with `--offline` because there is no network. It gets no rounds of compiler errors, since it can compile.

### Before the pilot

1. Every task once with `no-manuals`. A task that passes is replaced.
2. Every task once with `given`. If few of them compile, the search for pages is not what limits the result. The agent then gets the compiler's errors back as a message, as a developer would paste them, for a fixed number of rounds.
3. A pilot of the four arms on four tasks, one sample, to check the arms and count tokens: `category-totals`, `address-owners`, `message-rules` and `name-votes`.

Each step is paid and needs approval.

For step 2 the number of rounds is three. The errors come from compiling the program without the hidden tests, so a program that compiles and gives wrong answers gets no message. Both conditions get the rounds, since the errors alone may teach enough. The models are DeepSeek V4.1 Flash, GLM 5.4 and Qwen4 35B, all asked for low reasoning effort.

Steps 1 and 2 ran on 2026-12-23, once for each task, with at most 32,000 output tokens for an answer ([rows](../../results/written-in-blood/before-pilot.json)).

| Model | `no-manuals`, first answer | After three rounds | `given`, first answer | After three rounds | Of those, package tasks |
| :-- | :-- | :-- | :-- | :-- | :-- |
| DeepSeek V4.1 Flash | 0/16 | 1/16 | 8/16 | 14/16 | 11/12 |
| GLM 5.4 | 0/16 | 0/16 | 1/16 | 8/16 | 4/12 |
| Qwen4 35B | 0/16 | 0/16 | 1/16 | 8/16 | 5/12 |
| GLM 5.4, high effort | 0/16 | 1/16 | 7/16 | 15/16 | 11/12 |

- With `no-manuals` no package task passed on any model. `same-shard`, a trap task, passed after rounds of errors on DeepSeek and on GLM 5.4 at high effort, so it is replaced by `name-votes`.
- `message-rules` was reworded during the pilot. Its request named a `file: str` without saying that it is the file's text, and 5 of the first 6 answers from arms with tools took it for a path. The trials with the old wording are not counted, and the task is run again.
- The cap on model calls was raised from 32 to 64 during the pilot. Four `compiler` trials stopped at 32 while still working. They are run again and not counted. One `search-many` trial on `address-owners` also stopped at 32, got a new 32 calls with the message that its answer did not compile, and passed. It is counted.
- The cap is for each message. The skills, groups and search arms can get three more messages with compiler errors, each with a new cap, and `compiler` gets one message. Both `compiler-many` failures stopped at the cap, so this difference may be part of them.
- The counted DeepSeek trials on `address-owners`, `category-totals` and `name-votes` ran with the cap at 32, except two `compiler-many` reruns. All others ran at 64.
- The first three rows are at low effort. Low effort is not the same amount of work on each model. The median first answer with `given` had 11,130 output tokens on DeepSeek, 6,549 on Qwen4 and 1,324 on GLM 5.4.
- In the first answers a common reason for refusal was `let mut`, which Blood removed and its skill says not to write.
- `given` had Blood's skill and language guide with every task, and the signatures of the packages and standard modules that the reference program uses.
- With `given`, GLM 5.4 and Qwen4 at low effort pass 4 and 5 of the 12 package tasks. That leaves little room to see a difference between the arms on them.
- GLM 5.4 ran again at high effort. Its median first answer with `given` had 4,718 output tokens.
- fast-agent does not know GLM 5.4 at the pinned commit and leaves its reasoning setting out of the request. The trials use a model overlay that sends it.

### Analysis

The unit is the task. Differences are paired by task, with 95% intervals from resampling tasks. The main outcome is `Passed` on the 12 tasks that need a package, in the crowded setup. The 3 trap tasks are reported apart.

1. `groups` against `skills`, for packages that `skills` lists and for packages it does not.
2. `groups` against `search`.
3. Crowded against `-alone`, for each arm.

Reported as secondary: whether the needed pages were read, the `-as-shipped` cells, calls to other servers, calls and requests, and input tokens.

What would count against groups: `skills` or `search` passes as many tasks, or groups finds the pages more often and passes no more. The Groups draft says, of a small catalog tested with two local models, that groups save context and do not beat a list the model can read. No difference in `Passed` and a difference in tokens is a possible result here too.

### Not decided

- Tasks that do not name the product, such as work that has to survive a crash, where Pi Durable, Absurd, djs and dquickts all look possible. They would test choosing between servers. They need a scorer for each product.
- Whether tasks should need a tool from one server and a manual from another.
- Samples and tasks after the pilot.

### What the many-skills plan had that this one does not

A sweep of 24, 48 and 200 skills, a `flat-groups` arm, near neighbours written for the run, six tasks that need no skill, and five more models. This plan asks a different question with real documentation, and does not measure the effect of the number of skills.

### Related work

- [AgentSkillOS](https://arxiv.org/abs/2603.02176) finds skills through a tree in libraries of 200 to 200,000.
- [When Single-Agent with Skills Replace Multi-Agent Systems](https://arxiv.org/abs/2601.04748) reports that selection holds up to a library size and then drops.
- [CangjieBench](https://arxiv.org/abs/2603.14501) tests models on a new programming language, with and without retrieval.
- None of them compares MCP Groups with Skills over MCP.

### Follow-up, not part of this run

A decision model such as [Jev](https://docs.typesafe.ai/concepts/system-one) reads the request and picks the product and then the page. Pi can call such models, and no client we know of uses one to pick pages.

## Limits

- The limits above.
- 12 tasks need a package. Only a large difference between arms will be shown.
- For packages that `skills` does not list, a difference can come from the client's limit of 50 and not from the extension.
- Blood is pre-alpha and changes daily. The run holds for v0.0.20.

## Check

```bash
python scripts/manuals-summary.py
```

This recomputed the pass counts from the counted pilot rows on 2026-12-28. Rechecking which pages an agent saw requires the original histories.

A fresh model tried to refute the results against the raw rows and histories on 2026-12-23. The table held. It corrected the medians, the account of the call cap, and how many agents avoided the packages because they thought them unavailable.
