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
status: planned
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
| Tasks and samples | The use case is a developer whose agent has to use a library or language newer than the model. 6 requests, each for a program that needs at least two packages and facts from several places. One sample of each first, then two more. |
| Models | DeepSeek-V4.1-Flash-1017 at low effort, through the Hugging Face router, provider `deepinfra` |
| Harness | fast-agent with the draft Groups client from our fork, in the container kit |
| Measured | Passed: the hidden tests. Tokens: new input, cached input and output. Time: the model's and the tools', apart. Discovery: for each fact a task needs, the source where it was first seen, and the calls, tokens and seconds before it. |
| Versions | Blood v0.0.20 (`aca318d`) and fast-agent `a85045e46` |
| Plan | This card. The comparisons are under [Analysis](#analysis). No predictions yet. |
| Check | None yet |
| Raw data | None yet |

Results:

- Planned. No runs yet.

Main limits:

- One language, one model and one client.
- The repository holds more than the pages: source, tests and design notes. `files` against `repo` shows what that adds, and `files` against `skills` compares the same content.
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

### Discovery

- Each task comes with a list of facts that a right program needs, such as the package for a job, a function's signature, or a rule of the language that differs from others. The list is written with the task, before any run.
- A fact counts as seen at the first tool result that states it. The source is one of: package list, README, guide, signature file, source, test in the repository, compile error, output of the agent's own program, or web.
- A fact that was used and never seen is recorded as guessed.
- A script marks these by patterns. A reader checks one trial of each task and version against the script.

### Time

- fast-agent records the duration of each model request and each tool call. Both are summed for each trial, without the waits after a refused request. Start-up of the container is left out.
- The versions of a task run next to each other, so that a slow hour at the provider falls on all of them.
- At most three trials run at once, each limited to two processor cores of eight.

### Analysis

The unit is the task. Differences are paired by task, on passing first and then on tokens and time over tasks that both versions passed.

1. `files` against `skills` and `groups`: the same pages, from disk or from a server.
2. `files` against `repo`: what the rest of the repository adds or costs.
3. `compiler-only` against the rest. If it passes, the tasks do not need documentation.
4. In `both`: which source the agent opens first, and which it takes each fact from.

If every version with documentation passes nearly everything, the comparison is on cost only.

### Changes since the plan was written

- The first trials ran on the provider `pearl-research`, which refused many requests for its rate limit. The other five tasks run on `deepinfra`, and so does another run of the first task, `crate-intake`. Its earlier trials, on `pearl-research` and `cohere`, are kept apart and not counted.
- Two measures were added after the six trials of `docs-links` had been read: which of the task's packages the program uses, and its length in lines. All six programs passed, and three of them used neither package and had their own Markdown and XML parsers.
- Another experiment's checks ran on the same machine during part of `logo-check`, from 05:14 UTC on 2026-12-24. Times for compiling and running programs in those trials may be longer for it.

### Not decided

- How to fix one test of `pin-bot` before a larger round. When two neighbouring lines change, a patch can list both old lines first or go line by line. The request allows either and the test takes only the first. One program in the pilot, `compiler-only`, was marked down for it. It failed another test too, so its result stands.
- Whether to add a version with a search tool, which the pilot had.
- A second model.
- Where to run a larger round. Hugging Face sandboxes can limit the network and run many trials at once, but they run everything as one user, so an agent there could read the packages' source from disk.

## Limits

- The main limits above.
- The documentation server runs in the same container, so its answers take no network time.

## Check

None yet.
