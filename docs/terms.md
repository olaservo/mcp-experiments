# Terms

General terms first, then the shorthand used across the README, the experiment files and the results.

## Deferral, loading and search

From Ola:

> Deferral: a tool is declared and its schema is kept out of context, so its not loaded up front if not needed.
>
> Loading: a tool schema becomes visible to the model mid-conversation, placed after the existing context so the cached prefix still matches. a.k.a. cache-safe tool changes
>
> Search: something decides which tools to load, either the vendor's hosted search or the client (or the mcp server). (this one is the most clear to me)
>
> Groups needs deferral and loading and does not need search. The model names a group and the client already knows its tools. So for each API the question is whether the client can choose what loads.
>
> Loading is cache-safe in one direction only: OpenAI's and Meta's docs both say changing the loaded set later breaks the cache from that point.

## In brief

- Two servers ran in two rounds. Round one (2026-11-07 and 2026-11-08) is the as-generated groups server. Round two (2026-11-09) adds the rewritten one.
- Three task sets: v1 (14 tasks that name the product), v2 (20 that do not) and v3 (20 held out). Rounds and task sets are separate things: v2 ran in both rounds.
- The subset is 237 Cloudflare tools. Round one's servers also listed a `demo_info` tool, so its counts say 238.
- In the open-model runs, arm A sends every schema up front, arm B appends a group's tools to `tools` when it opens, and arm C keeps a fixed tool set and reads schemas as tool-result text. Arm D declares every tool deferred and loads a group's tools by reference. A phase is one user turn.
- `#19` is the Groups extension draft (the SEP), `#22` the positioning document with Options 1 to 3, and `flat`, `opt1`, `opt2`, `opt3` the server variants.

## Documents under test

- #19: the working group's draft [Groups extension](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/19), read at `15b2a5c`. It adds `groups/list` and `groups/get`. A group's tools come back from `groups/get` and stay out of `tools/list`.
- Options 1, 2 and 3: the three ways to combine Groups with Skills over MCP in the [positioning document](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/22) (#22), read at `5e9ff2f`.
- Skills extension: [SEP-2640](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2640), which serves skills through `skills/list` and `skills/get`.

## Catalog

- Subset: 237 tools from 10 products of Cloudflare's API MCP server ([cloudflare/mcp](https://github.com/cloudflare/mcp)), with five skills from [cloudflare/skills](https://github.com/cloudflare/skills). Round one counts say 238 because the servers also listed a `demo_info` tool until 2026-11-09.
- Full: all 3,036 tools, from 136 products. It ran locally until 2026-11-23 and is deployed since, as the Workers named in [`docs/running.md`](running.md#deployed).
- Dry run: every tool call returns the Cloudflare API request it would send and never sends it. A result is about 100 tokens.

## Server variants

Described in full in [`running.md`](running.md#variants).

- `flat`: every tool in `tools/list`, skills over the Skills extension.
- `opt1`: Option 1's Groups server. Groups with authored instructions, no skills.
- `opt2`, the as-generated build: Option 2. Groups, with a workflow group for each of the three skills that have API tools, which lists the skill. Descriptions as generated, two-level tree. 13 top-level groups on the subset and 139 on the full catalog.
- `opt2-rec`, the rewritten build, added in round two (2026-11-09). Round one (11-07 and 11-08) served `opt2` only. Option 2 rebuilt to one level of groups with task-vocabulary descriptions, grouped skills left out of `skills/list`. 22 groups on the subset and 271 on the full catalog.
- `opt3`: Option 3. Option 2's bundles served under the skills method names.

## Selection trial

- The trial shows a model the listing a client sees before it opens anything and asks for one pick: a group, a skill, a tool or none.
- Flat names: every tool's name and first description line, with no groups.
- Skill index: the five skill names and descriptions from `skills/list`.
- Task sets: v1 is 14 tasks that name the product, v2 is 20 that describe the job without naming it, and v3 is 20 held-out tasks written by two models the trials do not test.
- First-call rule: strict scoring counts only the tools that do the job. The first-call rule also accepts a lookup the job would start with, such as `zones_list`. It was decided after the results.
- Open models: Qwen 3.5 9B, Qwen3 14B, GLM-5.3 Flash, DeepSeek V4.1 Flash, Qwen3.6 35B-A3B, Gemma 4 26B, with thinking off. Qwen3 14B has a 40k context and skipped the schema arm and the 3,036 flat names.
- Hosted models: Opus, Sonnet and Haiku 5.5, GPT-6 Astra, GPT-6.1 Sol, GPT-6.1 Terra, GPT-6 Luna, Gemini 4 Argon, Gemini 3.8 Flash, Kimi K3.1 Pro, each at its lowest reasoning setting.
- Classifiers: the OpenAI Decisions API on GPT-6 Luna, and TypeSafe's Jev. Each takes the groups as a list of choices and returns a pick with no generated text.

## Claude Code conditions

- The mod: [`mods/groups`](../mods/groups), a Claude Code plugin that implements the Groups extension as three tools, `list_groups`, `open_group` and `read_skill`. See [`docs/running.md`](running.md#the-claude-code-mod).
- Tool search: Claude Code's built-in deferral of tool schemas. A deferred tool is listed by name and its schema loads when the model searches for it. A resident tool has its schema in the prompt.
- Headless session: one `claude -p` run with the built-in file and shell tools disallowed.
- `groups`: the mod against `opt2`, scoped tools deferred behind the host's tool search.
- `groups-rec`: the mod against `opt2-rec`, scoped tools deferred.
- `groups-rec-resident`: the same with tool search off and scoped tools registered resident.
- `flat-toolsearch`: the flat server behind the host's tool search, with the mod supplying the skill index and `read_skill`.
- `flat-all-schemas`: the same with tool search off, so every schema is in the prompt.

## Open-model runs

The loop is described in [`running.md`](running.md#the-open-model-agent-run).

- A, all schemas up front: all 237 schemas in `tools` from the first request.
- B, appending: starts with `list_groups`, `open_group` and `read_skill`, and appends a group's tools to `tools` when it opens.
- C, fixed tool set: those three tools plus `call_tool`, with nothing appended. `open_group` returns the schemas as tool-result text.
- D, deferred loading: all 237 tools in `tools` from the first request, each marked `defer_loading`. `open_group` answers with `tool_reference` blocks, which load the group's schemas. It ran on Baseten's own endpoint only.
- Scenario and phase: a scenario is six phases. A phase is one user turn that needs one or two tools from one group.
- Baseten and DeepInfra: the providers that serve the open models, reached through the Hugging Face router. Rows 14 and 15 also call Baseten's own endpoint, called Baseten direct.
- Cold: each session carries a unique id in its system prompt and in its first tool's description, so it reads nothing another session cached.
- Shared tool block: the id is left out of the tools, so sessions with the same tool list share its cached block. Row 13's cached arm A is a shared run made after a warm-up session.
- Padded results: about 2,000 tokens of filler added to every tool result.
- Strict and tolerant wrapper: the strict `call_tool` rejects a call whose tool name is nested inside `arguments`. The tolerant one accepts it and says what a rejected call was missing.
- Listing in the first tool: the group listing moved from the system prompt into the description of `list_groups`.

## Messages API runs

Rows 17 to 26. The commands are in [`running.md`](running.md).

- Every tool is sent in `tools` with `defer_loading`, so its schema stays out of the prompt until it is loaded.
- Search arm: the Messages API's BM25 tool search tool finds and loads tools. The model sees nothing about the tools first.
- Groups arm: the system prompt lists the groups of `opt2-rec` on the full catalog, and a client tool `open_group` answers with `tool_reference` blocks that load the group's tools.
- Key: for each step of a workflow task, the tools that count as doing it, in `scripts/workflow-answers.ts`.
- Required step: a step the job cannot be done without. A stated step is one the task mentions. An unsaid step is one it does not, such as looking up a zone's ID.
- Made-up result: these runs execute nothing on Cloudflare. A call gets a result written for the task, with the IDs a later step needs.
- The toolbox: Google's [MCP Toolbox for Databases](https://github.com/googleapis/mcp-toolbox) v1.18.0, run locally on a Postgres 18 container. It serves groups through its own extension, `com.google.cloud/toolbox.v1`.

## Bookshelf runs

The book-section runs of 2026-12-02. Write-up: [Book sections as resources](experiments/2026-12-02-bookshelf-resources.md).

- Unit: one MCP resource the model can read with `read_resource`, at a `book://` URI. On the unsplit shelf a unit is a chapter's opening or one of its top-level sections, as the bookshelf's contents resource lists them: 124 in the Handbook and 344 on the four-book shelf.
- Section: used for a unit in prose. The key section of a task is a unit.
- Part: a unit made by `--split`. Each section is cut at its subheadings and then at paragraph breaks into pieces of at most 4,000 characters, at the section's URI plus `~N`. The split shelf has 1,677 units, most of them parts. A read or citation of a part counts as its section.
- Group: a chapter, or a piece of front matter with no chapter number. 15 in the Handbook and 56 on the four-book shelf. In the fast-agent runs a book is also a group, with its chapters inside it.
- Description: a section's first paragraph, as the server gives it. A chapter opening's description, which is also its group's, is a chapter summary written by Claude.
- Listing: what the model sees before it opens or reads anything. `flat` lists every unit, `groups` every group, `search` and `fulltext` only the book titles.
- Key and alternates: the unit a task was written from, plus other units checked to answer it as well. "Read a key section" counts a trial that read either.
- Shelf: the books the server holds. "Handbook" is the *MCP Engineering Handbook* alone and "all" adds three other books, which add units to the listing but no tasks.
- Arms: `flat`, `groups`, `search` (BM25 over unit titles and descriptions), `fulltext` (BM25 over titles and text), `closed` (no tools or listing) and `given` (the key sections in the prompt). `fa-` arms run through fast-agent with the draft Groups extension.
- Task sets: the first, 39 tasks written by Sonnet 5.5 with a rule against the section's wording, and the second, 39 written by GPT-6.2 Sol without that rule.
- Graders: Sonnet 5.5 and GPT-6.2 Sol, each grading an answer correct, partial or wrong against the task's reference answer.
