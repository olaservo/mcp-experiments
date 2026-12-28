# MCP progressive disclosure evals

Experiments on the [Groups draft](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/19), [Skills](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/22), tool search, resources, deferred loading and long results.

Start with the [experiment index](docs/results.md). [Data and traces](docs/data-and-traces.md) links the records and explains which checks need private files.

## Recent comparisons

| Run | Recorded outcome |
| :-- | :-- |
| [Multi-step jobs](docs/experiments/2026-12-25-multi-step-jobs.md) | Haiku completed 101 of 110 with Groups and 94 with individual search. The 95% interval for the difference spans −5 to +17 percentage points. [Failures by task shape](docs/experiments/2026-12-25-multi-step-jobs.md#discovery-and-completion-by-task-shape). |
| [Real account](docs/experiments/2026-12-23-open-requests-search-and-groups.md) and [code faults](docs/experiments/2026-12-24-open-requests-code-faults.md) | On the code-fault tasks with other servers connected, both Groups and search passed 12 of 24. |
| [House rules](docs/experiments/2026-12-24-house-rules.md), [Groups and Skills](docs/experiments/2026-12-24-one-mechanism-for-groups-and-skills.md) and [search descriptions](docs/experiments/2026-12-25-tool-search-with-descriptions.md) | In the second Groups and Skills round, Groups passed 85 of 96, skills bringing tools 87 and groups pointing to skills 87. Plain skills passed 83. |
| [Written in Blood](docs/experiments/2026-12-23-written-in-blood.md) and [server or source](docs/experiments/2026-12-23-server-or-source.md) | In the second pilot, agents passed 5 of 6 with Groups and 6 with Skills. One sample per task. |
| [Bookshelf correction](docs/experiments/2026-12-05-bookshelf-stock-tools.md) and [installed Skills](docs/experiments/2026-12-06-bookshelf-groups-and-skills.md) | On Handbook questions Sonnet graded 46 of 117 Groups trials correct with the default reader and 83 with whole resources and shell access. [Groups as files](docs/experiments/2026-12-05-groups-as-files.md) tested traversal without a model. |

## Earlier measurements

The catalog studies used Cloudflare’s 3,036 tools with five published skills. The [pilot batches](docs/experiments/2026-12-05-cloudflare-pilots.md) are separate from the full real-account comparison. Later [reader trials](docs/experiments/2026-12-19-reader-tool-for-long-results.md) compare paging on the fetching tool with a separate reader [across three models](docs/experiments/2026-12-19-reader-tool-three-models.md).

One line per run or group of runs, with measured figures only. Each linked file in `docs/experiments/` opens with a setup diagram and a card: a short table of what was compared, on which catalog and models, how it was measured, and how to check it, then the headline results and main limits. The setup, the tables, the notes and the full limits follow. The commands in the last column recompute the figures from `results/` without calling a model. The Check section of each experiment file has the full command. Shorthand is defined in [`docs/terms.md`](docs/terms.md).

| Result | Details | Check |
| :-- | :-- | :-- |
| The flat `tools/list` for 3,036 tools is 1.38M tokens. A group listing is 3.9k tokens for 139 generated groups and 16.5k for 271 rewritten ones. | [Tokens](docs/experiments/2026-11-07-tokens.md), [second round](docs/experiments/2026-11-09-second-round.md#tokens) | `npm run compare`, against a running server |
| Ten hosted models picking a group from a listing: 16 to 20 of 20 in every groups arm, on both task sets. | [Second round](docs/experiments/2026-11-09-second-round.md#selection), [held-out](docs/experiments/2026-11-10-held-out-tasks.md) | `select.ts --replay` |
| Six open models on the full catalog: 10 to 19 of 20 on 139 groups with templated descriptions, 17 to 20 on 271 groups with rewritten descriptions. On the held-out tasks, 3 to 18 on the as-generated groups and 17 to 19 on the rewritten ones. | [Second round](docs/experiments/2026-11-09-second-round.md#selection), [held-out](docs/experiments/2026-11-10-held-out-tasks.md) | `select.ts --replay` |
| With each workflow listed as both a group and a skill, models answered with the skill alone on up to 4 of 20 tool tasks. With each listed once, on none. | [Second round](docs/experiments/2026-11-09-second-round.md#selection), [listing once](docs/experiments/2026-11-23-listing-each-workflow-once.md) | `select.ts --replay` |
| Claude Code, 20 tasks per model: Sonnet completed 20 in every condition, and Opus missed one. Input tokens per model: groups 1.54M to 1.75M, the host's tool search 1.51M to 1.60M, all schemas up front 15.9M to 17.4M. With tool search off, groups wrote 2.6 to 2.9 times as many tokens to cache as with it on, and used 1.4 to 1.8 times the input tokens. | [Task completion](docs/experiments/2026-11-09-second-round.md#task-completion) | `npm run trace:score -- --label traces2-public` |
| Open-model endpoints, six turns: appending a group's tools to `tools` sent 58.1k input tokens not read from cache on DeepSeek and 90.6k on GLM, against 38.8k and 32.7k for the fixed tool set. On the full catalog, appending re-read a median 19.2k and 22.4k tokens after an open, against 108 and 101. | [Cache after an open](docs/experiments/2026-11-12-open-model-agent-run.md#cache-after-an-open), [full catalog](docs/experiments/2026-11-13-follow-up-runs.md#the-full-catalog) | `npm run agent:score` |
| DeepSeek V4.1 Flash, 30 turns: with 2k-token results, appending sent 10.94M input tokens against 17.81M for all schemas up front from a cold start, and 1.03M not read from cache against 347.4k. With dry-run results, 274.3k not read from cache against 237.1k. | [30 turns](docs/experiments/2026-11-13-follow-up-runs.md#thirty-turn-sessions-and-larger-results), [more sessions](docs/experiments/2026-11-14-thirty-turn-deepseek.md) | `npm run agent:score` |
| A fixed tool set that returns schemas as text kept the cache on both Baseten endpoints. Turns completed: DeepSeek 90 of 90 against 87 for appending, Qwen3.6 84 against 85, Gemma 64 against 49, GLM 81 against 88, or 85 once the loop accepted a misplaced tool name. | [Completion](docs/experiments/2026-11-12-open-model-agent-run.md#completion), [cache after an open](docs/experiments/2026-11-12-open-model-agent-run.md#cache-after-an-open) | `npm run agent:score` |
| Baseten's own endpoint loads deferred tools by `tool_reference`. Loading a group that way re-read a median 33 tokens after an open, against 3.0k for appending. Through the Hugging Face router or OpenRouter the same request did not load the tools. | [Probes](docs/experiments/2026-11-19-deferred-loading.md#deferred-loading-probes), [arm D](docs/experiments/2026-11-19-deferred-loading.md#arm-d-on-baseten-direct) | `npm run agent:score` |
| One-call tasks: the Messages API's tool search returned a tool for the task in 117 of 120 trials. The same models picked an accepted group on 19 or 20 of 20. | [Held-out search](docs/experiments/2026-11-23-tool-search-held-out.md) | `search-run.ts --replay` |
| Jobs of three or four calls: Haiku called 187 of 210 required steps with search and 209 with groups. Opus called 206 and 210. | [Workflow tasks](docs/experiments/2026-11-24-workflow-tasks.md), [third Haiku run](docs/experiments/2026-11-24-workflow-tasks.md#third-haiku-run-with-call-arguments-recorded-2026-11-25) | `workflow-run.ts --replay` |
| In Haiku's second run, 13 of 15 missed unsaid steps were lookups the model searched for and the search did not return. Haiku's queries reach a fitting tool for 156, 193 and 202 of 210 steps at search limits 5, 10 and 20. Rewriting every description left it at 192. | [Misses](docs/experiments/2026-11-24-workflow-tasks.md#what-the-misses-are-from-a-review-of-the-trial-rows), [splits and ranks](docs/experiments/2026-11-26-search-splits-and-ranks.md), [rewrite](docs/experiments/2026-11-26-descriptions-with-tool-name.md), [limits](docs/experiments/2026-11-26-search-limit.md) | `search-fit.py`, and the `.txt` files in `results/search/` |
| A groups trial carries the group listing in every request. Its median trial read 2.3 to 3.2 times the input tokens of a search trial. | [Input tokens](docs/experiments/2026-11-24-workflow-tasks.md#input-tokens-in-the-second-run-and-the-opus-run) | `workflow-run.ts --replay` |
| A Postgres toolbox beside the Cloudflare catalog: both arms passed 11 of 11 repairs and 41 of 42 lookups. Groups read 2.6 and 4.9 times the input tokens of search. | [Second server](docs/experiments/2026-11-25-second-server.md), [lookups](docs/experiments/2026-11-25-second-server.md#lookups-with-execute_sql-taken-away) | `db-run.ts --replay` |
| Three servers serving the same tools: groups passed 48 of 48 lookups and search 46 of 48. Neither called the wrong server. | [Three servers](docs/experiments/2026-11-26-three-servers.md) | `samename-run.ts --replay` |
| Book sections as MCP resources, 39 questions, Haiku 5.5 over four books: answers graded correct on 91, 98 and 59 of 117 with a flat listing, chapter groups and search over titles and descriptions, and 96 with search over section text. Title search is lowest under a second grader and on a second task set. Split into 1,677 units: flat 93, groups 91, search over text 91, at median input tokens 492,889, 84,390 and 7,480. Opus over four books: 36, 32 and 27 of 39. | [Bookshelf](docs/experiments/2026-12-02-bookshelf-resources.md) | `bookshelf-run.ts --replay` |
| Real Cloudflare API calls through the fast-agent #19 client, 26 tasks, 3 samples: one-message tasks passed 359 of 360 trials across direct groups, groups under programmatic tool calling, and search under it, on Haiku 5.5 and DeepSeek V4.1 Flash. Conversations passed 14, 16 and 15 of 18 on Haiku and 18, 16 and 17 on DeepSeek, with no difference shown. Input tokens per trial on Haiku: 295,728, 242,968 and 48,692. Search made more lookups, and they varied more between samples. | [Cloudflare real API](docs/experiments/2026-12-06-cloudflare-real-api.md) | `real-summary.py` |
| Packaging pilot in Hugging Face sandboxes through Harbor, 2 database repairs with a house rule each, 3 samples, 24 trials on DeepSeek V4.1 Flash and GLM-5.3 Flash: the arm without the skill passed 0 of 12 and the arm with it passed 12 of 12. The repair alone was done in 24 of 24. All trials ran from one image with no error. | [Packaging pilot](docs/experiments/2026-12-18-packaging-pilot.md) | `harbor/packaging-pilot/scripts/summarize.py` |
| The SDK's default `SkillCatalog` lists every SKILL.md in `resources/list`, including one a group scopes. Option 3 serves the SKILL.md body as `instructions`, without the skill's entry, digests or link root. | [What the variants showed](docs/experiments/2026-11-07-tokens.md#what-the-variants-showed) | No command |

## Read more

- [`AGENTS.md`](AGENTS.md): notes for agents reading the repo.
- [`docs/results.md`](docs/results.md): all experiments and their status, linked to its file in `docs/experiments/`, and the limits that apply across runs.
- [`docs/terms.md`](docs/terms.md): the shorthand, such as arm letters and variant names.
- [`docs/results-files.md`](docs/results-files.md): what each file in `results/` holds. The redacted Claude Code traces are in [`results/traces/`](results/traces).
- [`docs/running.md`](docs/running.md): sources, variants, how to run the servers and the trials, the open-model agent loop, the deployed Workers, the Claude Code mod.

## Layout

- `src/`: the MCP server and its variants, with the vendored Cloudflare catalog in `src/vendor/`.
- `mods/groups/`: the Claude Code mod.
- `scripts/`: the runners, scorers and probes, named by experiment (`select`, `trace-`, `agent-`, `search-`, `workflow-`, `db-`, `samename-`).
- `docs/`: the experiment index and files, terms, and how to run everything.
- `tasks/`: the task sets and answer keys the runners read, and the database seeds in `tasks/db/`.
- `results/`: results grouped by experiment family. [`docs/results-files.md`](docs/results-files.md) lists them.

## Adding a run

Follow the [card format](../docs/card-format.md). Link the card in [the run index](docs/results.md) under the right status, list the data and trace access in [the register](docs/data-and-traces.md), and link both from the card. Record shared trials and missing histories. Keep private paths in the private register. Run `python scripts/check-index.py` here and `node scripts/build-index.mjs` at the repository root.

## License

Apache-2.0, see `LICENSE`. `src/vendor` carries generated tool definitions from cloudflare/mcp and skill files from cloudflare/skills, both Apache-2.0. `NOTICE` names them. The trace sessions are CC-BY-4.0 and say so in their README.
