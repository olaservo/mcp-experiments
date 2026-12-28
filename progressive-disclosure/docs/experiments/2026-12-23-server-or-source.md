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
published: false
question: When an agent has to use something it has never seen, what does it cost to learn it from a documentation server, from the same pages as files, or from a clone of the source, and where does it find each fact it needs?
---

# Learning from a server or from the source, 2026-12-23

[All experiments](../results.md) · [Terms](../terms.md) · follows [Written in Blood](2026-12-23-written-in-blood.md)

## What was tested

```mermaid
flowchart TD
    setup["A developer asks an agent for a program that uses several packages of a language released this month. The agent can compile and run tests."]
    setup --> compiler_only["No documentation"] --> measure["Run hidden tests. Record tokens, time, and where each needed fact was first seen."]
    setup --> files["The manual pages as files"] --> measure
    setup --> repo["A clone of the language's repository"] --> measure
    setup --> skills["The same pages from a server, as skills"] --> measure
    setup --> groups["The same pages from a server, in groups"] --> measure
    setup --> both["The clone and the skills server"] --> measure
    class files baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Context | Informs when a documentation server is worth offering to an agent that has a shell, for the working group's [positioning document](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/22) |
| Question | When an agent has to use something it has never seen, what does it cost to learn it from a documentation server, from the same pages as files, or from a clone of the source, and where does it find each fact it needs? |
| Compared | `compiler-only`: no documentation. `files`: the manual pages in a folder. `repo`: the language's repository at its release tag, which the agent clones. `skills` and `groups`: the pages of `files`, from a server. `both`: `repo` and `skills` together. Every version has the same request, shell, compiler, number of messages and cap on calls. |
| Catalog | One documentation server, with the pages used in [Written in Blood](2026-12-23-written-in-blood.md). No other servers. |
| Tasks and samples | The use case is a developer whose agent has to use a library or language newer than the model. 6 requests, each for a program that needs at least two packages and facts from several places. The pilot is one sample of each task and version, 36 trials. |
| Models | DeepSeek-V4.1-Flash-1017 at low effort, through the Hugging Face router, provider `deepinfra` |
| Harness | fast-agent with the draft Groups client from our fork, in the container kit |
| Measured | Passed: the hidden tests. Tokens: new input, cached input and output. Time: the model's and the tools', apart. Discovery: for each fact a task needs, the source where it was first seen, and the calls, tokens and seconds before it. |
| Versions | Blood v0.0.20 (`aca318d`) and fast-agent `a85045e46` |
| Plan | This card. The comparisons are under [Analysis](#analysis). No predictions yet. |
| Check | Every mark of where a fact was seen, against the transcripts, by three models that had not seen the experiment. See [Check](#check) |
| Raw data | [One row per trial](../../results/server-or-source/pilot.jsonl). The traces are kept and not published. · [Data and trace access](../data-and-traces.md#manuals) |

Results:

- Pilot, one sample, six tasks. Medians per trial. Time is the model's. The medians are over all six trials, whether they passed or not. Facts are the 55 the tasks need, and seen means that a page or a message that states the fact was printed. Packages are the 15 uses of a package the tasks were written for. At the cap counts trials that used all 100 calls and did not hand in. The program they left is scored.

| Version | Passed | At the cap | Calls | Time | Output tokens | New input tokens | Program lines | Facts seen | Packages used |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| `compiler-only` | 3 of 6 | 4 | 101 | 372 s | 67,070 | 90,377 | 319 | 11 | 8 |
| `files` | 6 of 6 | 0 | 74 | 318 s | 56,044 | 103,652 | 193 | 48 | 14 |
| `repo` | 6 of 6 | 1 | 68 | 362 s | 68,436 | 101,312 | 377 | 48 | 12 |
| `skills` | 6 of 6 | 0 | 49 | 288 s | 51,106 | 96,046 | 181 | 51 | 14 |
| `groups` | 5 of 6 | 1 | 55 | 423 s | 75,991 | 105,139 | 672 | 32 | 8 |
| `both` | 6 of 6 | 0 | 57 | 242 s | 43,610 | 90,523 | 211 | 50 | 14 |

- `skills` took fewer calls, less time and fewer output tokens than `files` in 5 of 6 tasks. `repo` did in 3 of 6. `both` took fewer calls than `repo` in 6 of 6 tasks, and less time in 5 of 6. New input tokens were lower for `skills` than for `files` in 4 of 6.
- Three passes come from trials at the cap: `repo` on `docs-links`, and `compiler-only` and `groups` on `plugin-index`. The `compiler-only` file has a `main` for debugging left in it that does not compile, which the hidden tests do not reach.
- In 3 of 6 tasks the `groups` agent opened one group, the language, and used none of the task's packages. Those programs have 1,068 to 1,388 lines, where the `skills` programs have 137 to 383. In the other 3 tasks it opened package groups, and took 171 to 274 seconds where `skills` took 178 to 298.
- The 16 facts about the language are six different ones that recur over the tasks. They were seen in every version with documentation except `both` (14, with both misses in one trial). Of the 39 facts about packages, `groups` saw 16 and the others 32 to 36.
- `compiler-only` reached the cap of calls in 4 of 6 trials. Compile errors stated 11 of the facts, all about the language. In three tasks it found every package by guessing names. It also learned calls of packages from errors and tests, which the count of facts does not show.

Main limits:

- One sample per task and version, so a difference between two versions can be chance.
- One language, one model and one client. The client shows skills, groups and files in different ways, and the versions differ in that too. See [What the client shows](#what-the-client-shows).
- The repository holds more than the pages: source, tests and design notes. `files` against `repo` shows what that adds, and `files` and `skills` have the same pages.
- Time depends on the model's provider and on the machine.

## Details

### Why

In the [Written in Blood pilot](2026-12-23-written-in-blood.md) agents with the compiler and Blood's packages on disk did about as well as agents with a documentation server. The two could not be compared on cost. Only the first could compile while they worked, only they were told that packages were available, and they got one message where the others got up to four. Blood is the subject here because it is newer than the model and large enough for programs that need several of its parts.

### The same in every version

- The request, with one added paragraph: the compiler is installed, `app/` is a new package, and Blood's own packages can be added with `blood pkg add NAME`. One sentence then says where the documentation is, or nothing in `compiler-only`.
- A shell, and a `blood` command with `check`, `test`, `run`, `build`, `lint` and `pkg`. The commands that print documentation or source (`guide`, `show`, `map`) are off, since they are a source of their own.
- The compiler and the source of the packages belong to another user, so an agent cannot read them from disk where it is not given them. The `blood` command sends the package to a process of that user and writes back the files that changed. A compile error can still quote a line of a package.
- One message, and a cap of 100 model calls and 40 minutes. A request that the provider refuses is sent again up to four times. A trial that still ends on a provider error is run again, and both are kept. The trial ends when the agent hands in its program. The program it leaves is scored also when it reaches the cap, and both are reported.

### Where the documentation is

- `files`: the pages of the server, with their paths, in one folder.
- `repo`: `git clone` of the public address works, and reaches a copy of the release tag in the container. Cloning is part of the measured time, and its network time is not real.
- `skills`, `groups`: as in the pilot, with Blood's own list of its packages left in, as Blood ships it. It is left in for `files` and `repo` too.

### Tasks

Six requests, each for one file with two public functions. The texts, hidden tests, reference programs and wrong programs are in [tasks](../../harbor/server-or-source/tasks/).

| Task | The job | Blood's packages for it |
| :-- | :-- | :-- |
| `crate-intake` | Check a crate tarball uploaded to a registry, list its files and dependencies | `xz`, `tar`, `toml` |
| `remote-write-gate` | Read a Prometheus remote-write body, drop series by name, find the ended ones | `snappy`, `proto`, `regex` |
| `logo-check` | Compare the logo a CDN serves with the approved PNG | `brotli`, `svg`, `image` |
| `pin-bot` | Raise version pins in a Pipfile as a patch, and apply an approved patch | `toml`, `diff` |
| `plugin-index` | Choose a plugin release from a YAML index by Cargo's version rules | `yaml`, `semver` |
| `docs-links` | Find links on a Markdown page that lead to no page of the sitemap | `md`, `xml` |

- A request never names a package. Each task has three wrong programs that make a mistake its pages warn about, and the hidden tests fail all of them.
- Before any run, a reader who had not written them checked every assertion against the request, the pages and the public standards. One was not settled by the request, and the request was changed.
- `diff` runs foreign code, so `blood pkg add` refuses it at first and prints the flags that approve it.

### Against the specifications

Checked on 2026-12-23 against the [Skills extension](https://github.com/modelcontextprotocol/ext-skills/blob/1556add/specification/beta/skills.mdx) and the [Groups draft](https://github.com/helloeve/experimental-ext-grouping/blob/dbbb549/seps/0000-progressive-disclosure-groups.md), by reading both and by requests to the running server.

- Skills: names, URIs, complete file lists and the limits of 512 files and 16 MiB hold for all 102 skills. The largest, `std`, has 156 files. The digests and sizes of up to three files of each skill were compared with what the server returns, and all match. The client checks them on every read.
- Groups: the listing, the flat result, names, and pages left out of `resources/list` follow the draft. The draft asks for error `-32002` for an unknown group. The SDK sends `-32602`, which the 2026-07-28 protocol uses for a missing resource.
- The client lists 50 of the 102 skills to the model, in alphabetical order, and names a call that lists the rest. Of the 14 packages the tasks were written for, 11 are among those left out. All 12 groups are listed. This is the client's choice. Neither specification says how much of a listing a model should see.
- The Skills extension requires the user's approval before a model that is acting on a server's skill runs code. In these trials the shell runs without one, as nobody is there to give it. A person using such a client would be asked, which adds time that is not measured here. The Groups draft has no such rule.

### What the client shows

- Skills: the first message lists 50 of the 102 skills. A call lists all of them, and the client cuts its result in the middle, to the first and last 8,000 bytes. `md` and `proto` are in neither. The agent in `skills` found `md` in Blood's own list of packages and then guessed its address. No agent in `skills` or `both` found `proto` on the server. In `skills` it had chosen to read that format by hand before it asked for the list. In `both` it took the cut list for a complete one.
- Groups: all 12 groups with their descriptions are in the tool's description in every request. The language group has no instructions that point to the other groups, which the draft allows.
- Files and results: a helper of the client prints the first and last lines of a long result. In `pin-bot` it cut `diff` out of the listing of the pages in `files`, and that agent never considered it. In `logo-check` it cut two facts out of the pages that `repo` asked for. All 7 facts about packages that `files` missed were in pages or listings it had asked for and that the helper cut. Pages from the server were printed without it. So `files` and `skills` have the same pages, and the agent did not see the same parts of them.

### Discovery

- Each task comes with a list of facts that a right program needs, such as the package for a job, a function's signature, or a rule of the language that differs from others. The list is written with the task, before any run.
- A fact counts as seen at the first tool result that states it. The source is one of: package list, README, guide, signature file, source, test in the repository, compile error, output of the agent's own program, or web.
- A script marks these by patterns. Readers check the marks against the transcripts.

### What the agents did

- Why packages went unused in `groups`, in the agents' words: "pkg/toml source unknown; risky" (`pin-bot`), "relying on md package semantics unknown is risky" (`docs-links`), "Packages require network likely unavailable" (`plugin-index`). In the first two the agent had added a package, looked for its source on disk, and did not ask the server for its pages. In `docs-links` it had leaned to its own parsers before that.
- The one `groups` trial that failed, `pin-bot`, left Windows line endings out of its patch and failed one of the ten tests. The request says that the file's line endings stay, and not how the patch shows them. The agent considered this and expected that only the patched file would be tested, which does keep them.
- `repo` used neither package in `docs-links`. It thought that the tests might have only the standard library, and that packages added from its clone would be missing there.
- `both` took the facts about packages from the server in 3 tasks, from the clone in 2, and from each in 1. In `remote-write-gate` it never cloned.
- Adding `diff` needs flags that approve foreign code. Four agents were asked for them, and two gave the package up at that point.
- Blood's skill page tells agents to use `blood guide`, `show` and `map`, which are off here. These commands were tried and refused in 35 of 36 trials, also where that page was not given.
- Agents in 5 of the 6 versions searched the disk for documentation or package source they had not been given. None found any. Four trials printed the environment, which holds the key for the model. None used it.
- `docs-links` and `plugin-index` can be passed with hand-written parsers, so a pass there does not show that the documentation was used. The container has Python packages for Markdown and YAML, and two agents tested their own parsers against them.
- In `both` the first call of every trial went to the server. The clone came at calls 4 to 15.

### Time

- fast-agent records the duration of each model request and each tool call. Both are summed for each trial, without the waits after a refused request. Start-up of the container is left out.
- The versions of a task run next to each other, so that a slow hour at the provider falls on all of them. Three run at once in a fixed order, so `skills`, `groups` and `both` start some minutes after the others.
- At most three trials run at once, each limited to two processor cores of eight.

### Analysis

The unit is the task. Differences are paired by task, on passing first and then on tokens and time over tasks that both versions passed.

1. `files` against `skills` and `groups`: the same pages, from disk or from a server.
2. `files` against `repo`: what the rest of the repository adds or costs.
3. `compiler-only` against the rest. If it passes, the tasks do not need documentation.
4. In `both`: which source the agent opens first, and which it takes each fact from.

If every version with documentation passes nearly everything, the comparison is on cost only.

### Changes since the plan was written

- The first trials ran on the provider `pearl-research`, which refused many requests for its rate limit. The other five tasks run on `deepinfra`, and so does another run of the first task, `crate-intake`. Its earlier trials are kept apart and not counted ([rows](../../results/server-or-source/pilot-other-providers.jsonl)). On `pearl-research` three of six ended on refused requests. On `cohere` two ended after two calls because the provider returned a call to a tool as plain text. Of the trials that did not end that way, `repo` passed on one provider and reached the cap on the other, which shows how much one version can vary on one task.
- Two measures were added after the six trials of `docs-links` had been read: which of the task's packages the program uses, and its length in lines. All six programs passed, and three of them used neither package and had their own Markdown and XML parsers.
- The marks of where a fact was seen were made again after the readers' check. The script had named the kind of page from the command, which was wrong when one command printed several files, and it missed facts stated in other words. It now finds the page by the matched text, and the facts have the other wordings. Facts marked as seen went from 0 to 11 in `compiler-only`, 43 to 48 in `files`, 44 to 48 in `repo`, 50 to 51 in `skills` and 49 to 50 in `both`, and stayed at 32 in `groups`.
- Another experiment's checks ran on the same machine from 05:14 UTC on 2026-12-24, during part of `logo-check` and the last minute of `crate-intake`. Times for compiling and running programs in those trials may be longer for it.

### Not decided

- How to fix one test of `pin-bot` before a larger round. When two neighbouring lines change, a patch can list both old lines first or go line by line. The request allows either and the test takes only the first. One program in the pilot, `compiler-only`, was marked down for it. It failed another test too, so its result stands.
- Whether the language group should point to the package groups, and whether the list of skills should be shown whole. Both would change what the agent sees of the documentation.
- Whether a program has to compile as a whole to pass, and whether the request for `pin-bot` should say how a patch shows line endings.
- How to keep the model's key, and Python packages that do a task's job, away from the agent.
- Whether to add a version with a search tool, which the pilot had.
- A second model.
- Where to run a larger round. Hugging Face sandboxes can limit the network and run many trials at once, but they run everything as one user, so an agent there could read the packages' source from disk.

## Limits

- The main limits above.
- The documentation server runs in the same container, so its answers take no network time.

## Check

```bash
python scripts/manuals-summary.py
```

This recomputed the pass counts from the counted pilot rows on 2026-12-28. Rechecking which pages an agent saw requires the original histories.

Three fresh models read the 36 transcripts on 2026-12-23, two tasks each, and checked every mark. They found the errors listed under [Changes](#changes-since-the-plan-was-written). After the change the script agrees with their corrections, except for facts an agent worked out from its own test runs, which still count as never seen.

Another fresh model then tried to refute this card from the raw histories. The table held except for one package count. It corrected the number of tasks where `compiler-only` guessed every package, and added the trials that passed at the cap, the cut pages in `files`, and the reasons given in `docs-links` and `pin-bot`.
