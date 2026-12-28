# Results files

[All experiments](results.md) · [Data and traces, including December runs](data-and-traces.md)

`results/` groups files by experiment family. Some runs keep rows under `runs/`. The card links the exact inputs for each check. The task definitions the runners read are in the top-level `tasks/`, with the database seeds in `tasks/db/`. Paths below are relative to each heading's folder.

## results/tokens/

The `npm run compare` output.

- `2026-11-07-deployed.txt`: the four variants on the deployed Workers, characters / 4, Turnstile only.
- `2026-11-07-deployed-tasks.txt` and `2026-11-07-full-local.txt`: the token tables in [the token measurements](experiments/2026-11-07-tokens.md), tiktoken, three tasks.
- `2026-11-09-deployed.txt`: the token table and per-group task load for the second round, `flat`, `opt2` and `opt2-rec` on the deployed Workers and `opt1` and `opt3` locally.

## results/select/

- `2026-11-07-select-*.jsonl` and `.txt`: the v1 set's raw answers and summaries.
- `2026-11-07-select2-*.jsonl` and `.txt`: the v2 set's first run, without the skill index, with the per-task matrix.
- `2026-11-08-select2-*.jsonl` and `.txt`: the v2 set with the skill index, every mode and model. The tables in [the v2 selection trial](experiments/2026-11-07-selection-v2.md) come from these.
- `2026-11-09-select2-*.jsonl` and `.txt`: the second round's selection runs. Labels with `-rec` are `opt2-rec`, `-rec-dup` the same with every skill listed.
- `2026-11-10-select3-full-*.jsonl`: the held-out tasks' selection runs on the full catalog. Labels with `-rec` are `opt2-rec`.
- `2026-11-12-select2-*-deepseek-baseten.jsonl` and `.txt`: DeepSeek V4.1 Flash's seven second-round cells, run again in full. They replace its rows in the 2026-11-09 files, which are kept.
- `2026-11-23-select2-subset-groups-s5.jsonl` and `-dedup-s5.jsonl`: the open models on the subset with every skill listed and with each workflow listed once. `2026-11-24-select2-subset-groups-hosted-s5.jsonl` and `-dedup-hosted-s5.jsonl`: Opus, Gemini 3.8 Flash and Kimi on the subset. `2026-11-24-select2-full-groups-s5.jsonl` and `-dedup-s5.jsonl`: those three and DeepSeek on the full catalog. `--replay` prints each summary.

## results/traces/

- `traces-public/`: the 180 redacted sessions, their index and scored summary. The summary is in the scorer's 2026-11-08 format, and the current scorer prints the same values in more columns.
- `traces2-public/`: the second round's 300 redacted sessions, their group-open logs, index and scored summary.

## results/agent/

- `2026-11-13-agent-*.jsonl`: the open-model agent run, one row per model request. `arm-b`, `arm-c` and `arm-a-rerun` are the cold runs for the Baseten models (`arm-a` holds the first attempt, made before the account ran out of credit), the `-shared` files the runs with the tool block shared between sessions, and the `-deepinfra` files Qwen3.6 and Gemma, with the two repeated Gemma sessions in `-deepinfra-rerun`. `ref-groups-rec` and `pilot-flat-toolsearch` are Sonnet through Claude Code. The `smoke-*` files are the one-scenario checks made before the task script was committed. The scorer drops a session that ended in an error when the same sample was run again, or when it finished no phase.
- `2026-11-13-agent-summary.md` is `npm run agent:score` over the arm, reference and pilot files, `-as-committed` the same with the rubric code as committed before the runs, and `2026-11-13-agent-probe.txt` the endpoint probe.
- The 2026-11-13 follow-up runs are `arm-c-lenient*` (the tolerant wrapper), `full-*` (the full catalog, with `full-b-listing` the listing in the first tool) and `chain30-*` (30-turn sessions, `-pad` with padded results), with `2026-11-13-agent-summary-followup.md`, `2026-11-13-agent-summary-chains.md` and `2026-11-13-agent-probe-order.txt`. Their files record `4f0a982` in their headers. They ran from the working tree that became `6e59282`, which is where their flags were committed.
- `2026-11-14-agent-chain30-*.jsonl` and `2026-11-15-agent-chain30-*.jsonl`: samples 2 and 3 of the DeepSeek chained cells, and arm A with a shared tool block in `a-shared` and `a-shared-pad`, with its warm-up sessions in `a-shared-warm`. They hold the sessions that ended in a provider error and their re-runs. `2026-11-14-agent-summary-chains.md` is `npm run agent:score` over these and the 2026-11-13 chained files.
- `2026-11-19-agent-probe-deferred.txt` and `2026-11-20-repro-deferred-loading.txt`: the deferred loading probe through the router and on Baseten direct, and the one-tool reproduction. `2026-11-20-agent-probe-*.txt` and `2026-11-21-agent-probe-*.txt`: the same probe through OpenRouter, and the OpenAI Responses, Gemini and Anthropic probes.
- `2026-11-20-agent-direct-*.jsonl`: DeepSeek arms A, B, C and D on Baseten's own endpoint, with `-shared` for the shared tool block. `2026-11-20-agent-chain30-d-direct*.jsonl`: arm D's 30-turn sessions, with the sessions that ended in HTTP 429 and their re-runs. `2026-11-20-agent-summary-direct.md`, `-direct-shared.md` and `-chain30-d-direct.md` are `npm run agent:score` over them. `2026-11-20-agent-smoke-d-direct.jsonl` is the check made first.

## results/search/

- `2026-11-24-search-v3-full.jsonl`: the tool search run on the held-out tasks, one row per trial with the queries, the tools returned and the tools called. `npx tsx scripts/search-run.ts --replay` prints its tables. `2026-11-24-search-replay-v3-full.txt` is `scripts/search-replay.ts` over it.
- `2026-11-24-search-returned.txt`: `scripts/search-returned.ts` over `2026-11-24-search-v3-full.jsonl` and the second Haiku and the Opus workflow search files.
- `2026-11-25-search-probe.jsonl` and `.txt`: the 20-query probe of the search, one row per query with the query sent and the tools returned.
- `2026-11-26-search-mechanics.jsonl`: the run on what the search indexes, how it splits words and how it breaks ties, one row per request. `scripts/search-fit.py` prints the figures from it.
- `2026-11-26-search-rewrite.jsonl` and `-10.jsonl`: the third Haiku run's queries sent again on the served and rewritten catalogs, at limit 5 and at limit 10, one row per request with the query and limit sent and the tools returned. `2026-11-26-search-rewrite-20.jsonl`: the same queries at limit 20 on the served catalog. `2026-11-26-search-rewrite.txt` is `scripts/search-rewrite.ts --score` over the three.
- `2026-11-26-search-replay-opus.jsonl` and `.txt`: the Opus search run's queries at limits 5 and 10, and their score.

## results/workflow/

`tasks/workflow-tasks.json` at the top level holds the key as last revised, before the third Haiku run, so `scripts/workflow-run.ts --replay` over any of these files scores it with that key.

- `2026-11-24-workflow-haiku-search.jsonl` and `-groups.jsonl`: the first run on Haiku, one row per trial with the searches or opens, the tools loaded and the tools called. `2026-11-24-workflow-haiku.txt` is `--replay` over both, printed with the first key.
- The `2026-11-24-workflow-haiku-*-v2` files: the second run.
- `2026-11-24-workflow-opus-search.jsonl`, `-groups.jsonl` and `2026-11-24-workflow-opus.txt`: the Opus run.
- `2026-11-25-workflow-haiku-search-v3.jsonl`, `-groups-v3.jsonl` and `2026-11-25-workflow-haiku-v3.txt`: the third Haiku run, with a `calls` field holding each call's arguments.

## results/db/

- `2026-11-25-db-haiku-search-smoke.jsonl` and `-groups-smoke.jsonl`: the two-server database run, one row per trial with the searches or opens, the tools loaded, each call with its arguments, and whether the check passed. `npx tsx scripts/db-run.ts --replay` prints the tables.
- `2026-11-25-db-find-haiku-search.jsonl`, `-groups.jsonl` and `2026-11-25-db-find-haiku.txt`: the lookup tasks on the two servers with `execute_sql` left out, and the tables printed from both files.

## results/samename/

- `2026-11-26-samename-haiku-search.jsonl`, `-groups.jsonl` and their `.txt`: the three servers with the same tools, one row per trial with the searches or opens, the tools loaded and each call with its server. `npx tsx scripts/samename-run.ts --replay` prints the tables.

## results/bookshelf/

- `2026-12-02-{haiku,opus}-{handbook,all}-{flat,groups,search}.jsonl`: one row per trial after a header, with the groups opened or queries sent, the units listed to the model, the units read and cited, and tokens. No answer text. `-judge.jsonl` beside each holds Sonnet 5.5's grade of each answer. `npx tsx scripts/bookshelf-run.ts --replay` prints the tables.
- `2026-12-02-pilot-*`: five-task pilots of each arm, not in the write-up.
- The stock reruns use `2026-12-05-fast-agent-haiku-all-` or `2026-12-06-fast-agent-haiku-all-` and the arm suffix. `-stock` uses the harness reader, `-shelf` selects the other three books, `-skills` installs navigation skills, `-noinstr` removes server instructions and `-full-shell` gives whole resources with file access. The flat `-probe` is a subset.
- Each trial file starts with a header. Join `-judge.jsonl` (Sonnet) and `-judge-gpt-6.2-sol.jsonl` by task ID and sample within an arm. [Recount](../scripts/bookshelf-stock.py) both cards with `python scripts/bookshelf-stock.py`. The [Skills comparison](experiments/2026-12-06-bookshelf-groups-and-skills.md) uses the Groups rows from the [stock rerun](experiments/2026-12-05-bookshelf-stock-tools.md).
- The original checkout retains private `.answers.local.jsonl` files because some answers quote books at length. The reference answers are in `tasks/bookshelf-references.json` and the catalog's hashes in `tasks/bookshelf-catalog.json`.

## results/tasks/

- `v3/`: the held-out tasks and every writer reply.
- `workflow/`: the workflow tasks and every writer reply.

Files were moved into these folders on 2026-11-27. Headers written before then name input files at their old paths, such as `scripts/db-find-tasks.json` for `tasks/db-find-tasks.json` and `results/<file>` for `results/workflow/<file>`.

Re-runs that reproduced an earlier file were not kept, and the 2026-11-02 file from the build against the earlier drafts was removed. This repository starts from a single commit. The private predecessor repository holds the earlier history.

## Files a later file replaces

They are kept so earlier write-ups can be checked.

- `results/select/2026-11-09-*`: DeepSeek V4.1 Flash's rows are replaced by the `2026-11-12-select2-*-deepseek-baseten` files.
- `results/agent/2026-11-13-agent-arm-a.jsonl`: the first arm A attempt, cut short by an HTTP 402. Use `arm-a-rerun`.
- `results/workflow/*.txt`: each was printed with the answer key as it stood that day. `--replay` scores with the key in `tasks/workflow-tasks.json`, last revised before the third Haiku run. The Opus summary shows 201 search steps and its replay shows 206.
- `results/traces/traces-public/`: its scored summary is in the scorer's 2026-11-08 format. `trace:score` prints the same values in more columns.
