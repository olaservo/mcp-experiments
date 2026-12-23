---
card_format: 1
tags:
  - experiment-card
  - topic/client-behavior
  - harness/pi
  - mode/ptc
  - model/haiku-5-5
  - model/sonnet-5-5
date: 2026-12-19
status: not-reviewed
published: false
question: When an agent works through code mode and not direct tool calls, does a task that needs a small part of a large resource still read all of it over MCP, and how much of it reaches the model?
---

# Code mode over MCP Resources, 2026-12-19

[All experiments](../results.md) · problem statements 2 and 3 in [experimental-ext-filesystems](https://github.com/modelcontextprotocol/experimental-ext-filesystems/blob/main/docs/problem-statements.md)

## What was tested

```mermaid
flowchart TD
    setup["A support lead asks an agent why customers could not log in this week. The agent counts login errors in a large log and finds the login tickets, both served as MCP resources."]
    setup --> direct["pi with the server exposed as direct tools"] --> measure["Correct answer, input and output tokens, resources/read calls and bytes on the wire"]
    setup --> codemode["pi with the server exposed through codemode, its default"] --> measure
    class direct baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Client behavior |
| Context | Branch `docs/code-mode` (`79d60ed`) of [experimental-ext-filesystems](https://github.com/modelcontextprotocol/experimental-ext-filesystems/tree/docs/code-mode), which names code mode in problem statements 2 and 3. |
| Question | When an agent works through code mode and not direct tool calls, does a task that needs a small part of a large resource still read all of it over MCP, and how much of it reaches the model? |
| Compared | `direct`: the server's `exposure` set to `direct`, so the model calls `list_mcp_resources` and `read_mcp_resource` itself. `codemode`: pi's default exposure, so the model writes scripts that call the same tools, and only what a script returns reaches the model. pi's built-in `read`, `bash`, `edit` and `write` tools are on in both arms. |
| Server and client | A plain MCP server of ours with core `resources/list` and `resources/read` only, no search, range or extension methods. It serves 150 tickets at `file:///tickets/<id>.md` and a 9.3 MB, 125,278-line `file:///logs/app.log`, generated in memory from a seed, and logs every message's size. Client: pi as released, no changes. |
| Tasks and samples | Use case: a support lead asks an agent why customers could not log in this week, working from a ticket system and an application log the agent reaches only over MCP. Two tasks: count the `ERROR` lines that mention login between 14:00 and 15:00 UTC (key 13), and list the tickets created since Monday that are about customers who cannot log in or sign in (key 4 ids). 5 samples per task, arm and model, 40 trials. None crashed, timed out or were left out. 4 pilot trials on Haiku 5.5 are not counted. |
| Models | Claude Haiku 5.5 and Claude Sonnet 5.5 through OpenRouter, pi's default thinking level `medium`. |
| Harness | pi, `@earendil-works/pi-coding-agent` 1.10.0, `-p --mode json`, with `--no-skills` and `--no-context-files`, a fresh agent dir per trial and an empty working directory. |
| Measured | Correct: the `ANSWER:` line equals the key (the count, or the set of ids). Input tokens (uncached, cache read and cache write summed) and output tokens per trial, from pi's session. Turns per trial. `resources/read` calls and result bytes per trial, from the server's wire log. |
| Versions | pi 1.10.0 (pi-mcp direct output limit 20 KB, codemode output limit 10,000 tokens), `@modelcontextprotocol/sdk` 1.32.3, Node 24.19.0, experiment code in [`runs/2026-12-19-code-mode-over-resources/`](../../runs/2026-12-19-code-mode-over-resources/). |
| Plan | This card, written 2026-12-16 before the runs with the use case, arms, tasks and scoring. It was kept in private notes without version control until it was added here on 2026-12-23, so there is no commit from before the runs. It predicted about the same bytes over MCP in both arms. |
| Check | `node summarize.mjs && node cells.mjs`, under [Check](#check), rerun 2026-12-23, figures reproduced. |
| Raw data | [`runs/2026-12-19-code-mode-over-resources/`](../../runs/2026-12-19-code-mode-over-resources/): `results.json`, and `summary.json` and `wire.jsonl` for each trial. The pi sessions are not cleaned or published. |

Results:

- Correct: 40 of 40. 5 of 5 in every task, arm and model.
- Log, MCP reads: `direct` read the log once in 10 of 10 trials (9.5 MB). `codemode` read it 2 to 4 times in 10 of 10 (19 to 38 MB), once per script that used it.
- Log, input tokens: median 84,725 `codemode` and 91,726 `direct` on Haiku 5.5, 70,420 and 90,262 on Sonnet 5.5.
- Tickets, MCP reads: `codemode` read all 150 tickets in one script in 10 of 10. `direct` read all 150 in 5 of 5 on Haiku 5.5. On Sonnet 5.5 it read 58 to 150 (median 59), chosen by subject.
- Tickets, input tokens: median 68,678 `codemode` and 140,454 `direct` on Haiku 5.5, 56,359 and 113,251 on Sonnet 5.5. Output tokens: 1,689 and 15,427 on Haiku 5.5, 1,098 and 6,822 on Sonnet 5.5.
- `codemode`: 20 of 20 trials opened with `api("mcp__support_data")`, a namespace that does not exist, before finding `tools.list_mcp_resources`.

Main limits:

- The log is 9.3 MB, where the use case's log is several GB. Both tasks were easy enough that every trial was correct.
- In pi, `direct` cuts a large result to 20 KB for the model and saves the whole text to a temp file. The model then searched that file with `bash`, so in `direct` the model does not see only tool results.
- One harness and one server, with core Resources only.

## Details

### Why pi

pi is the one released harness found that exposes MCP servers through code mode by default (`packages/coding-agent/src/core/mcp-servers.ts:131` at `7a5303e`). Its three resource tools take the server's widest exposure, so a codemode server's resource tools are callable from scripts. Scripts get MCP results whole. The model gets only the script's output, cut to head and tail past 10,000 tokens with the full text saved to a temp file. In direct exposure, a tool result over 20 KB is cut in the middle (`packages/mcp/src/output-limit.ts`, `MCP_OUTPUT_MAX_BYTES`), and the full text is saved to a temp file whose path the model is given. Both limits are the same in the 1.10.0 package that ran.

The other code-path reads, for a later arm:

- goose `b76a9970c`: Code Mode is the `code_execution` platform extension, off by default. Scripts call `extensionmanager__read_resource` through `tools.call`, which returns text resources only.
- Codex `5158940af5`: `code_mode` is `UnderDevelopment` and off. `read_mcp_resource` is callable from code and returns the whole resource, blobs included.
- fast-agent `9221a95e` (0.10.85): PTC is released. `get_resource` is callable from PTC code and cuts text at 4,000 characters, so the log task cannot be done through it.

### Fixtures

- Tickets: 150 Markdown tickets created over 2026-11-02 to 2026-12-16, 41 of them about login. Login tickets use eight subjects, three of them generic ("Urgent: team blocked", "Issue with account access", "Problem since the update"). "Problem since the update" also heads other tickets. The listing gives each ticket's id and subject, and no date.
- Log: one line every 0.5 to 4.5 seconds from 2026-12-13T00:00Z to 15:00Z on the 16th. Login `ERROR` lines appear throughout, and the last hour also holds `WARN` login lines and other `ERROR` lines.
- `node fixtures.mjs` prints the key from the seed.

### Per cell

Medians over 5 trials. Reads give the range when it varied.

| Model | Task | Arm | Correct | Turns | Input tokens | Output tokens | resources/read calls | MB over MCP |
| :-- | :-- | :-- | --: | --: | --: | --: | --: | --: |
| Haiku 5.5 | log | codemode | 5/5 | 10 | 84,725 | 1,733 | 3 (2 to 4) | 28.42 |
| Haiku 5.5 | log | direct | 5/5 | 5 | 91,726 | 1,318 | 1 | 9.49 |
| Haiku 5.5 | tickets | codemode | 5/5 | 9 | 68,678 | 1,689 | 151 | 0.06 |
| Haiku 5.5 | tickets | direct | 5/5 | 7 | 140,454 | 15,427 | 150 | 0.06 |
| Sonnet 5.5 | log | codemode | 5/5 | 7 | 70,420 | 1,243 | 3 (2 to 3) | 28.42 |
| Sonnet 5.5 | log | direct | 5/5 | 5 | 90,262 | 1,035 | 1 | 9.49 |
| Sonnet 5.5 | tickets | codemode | 5/5 | 6 | 56,359 | 1,098 | 150 | 0.06 |
| Sonnet 5.5 | tickets | direct | 5/5 | 7 | 113,251 | 6,822 | 59 (58 to 150) | 0.04 |

### What the agents did

- `codemode`, log: in the pilot, the first script that read the log tried to keep it with `store()`, which holds at most 262,144 characters of JSON, and failed. In the clean trials, each script that needed the log read it again and filtered it in the script. Only counts and sample lines reached the model.
- `direct`, log: one `read_mcp_resource` call. The model saw 20 KB of head and tail, then ran `grep` on the saved file.
- `codemode`, tickets: one script read every ticket with `Promise.allSettled` and returned only this week's tickets. Some scripts built the URIs from the id range, others from the listing.
- `direct`, tickets: Haiku 5.5 issued one `read_mcp_resource` call per ticket, in parallel batches, so every ticket body entered the context. Sonnet 5.5 read the saved copy of the cut listing with `bash`, dropped tickets whose subjects were clearly unrelated, and read the rest. One reply said it could miss a login ticket under an unrelated subject.
- In `direct`, 6 of 10 Sonnet 5.5 trials read pi's own `codemode.md` or `mcp.md` docs from the install folder.
- pi left a full copy of each cut result in the temp directory: 87 files and 393 MB over the run, removed after it.

### Pilot

The 4 pilot trials (Haiku 5.5, one per task and arm) were all correct. Nothing was changed after them.

### Fit to the use case

The tasks are fair instances of the two lookups the support lead needs. The log is far smaller than the use case's, which makes the task easier: a 9.3 MB result fits in a QuickJS script and a temp file, and the run cannot show what happens at several GB. The ticket listing carries subjects, as a ticket system's would, which let Sonnet 5.5 skip reads.

## Limits

- Synthetic fixtures, with a 9.3 MB log and 150 tickets.
- Every trial was correct, so the run shows cost and traffic, not a difference in accuracy.
- One harness, one server, core Resources only. The server has no search or range method, by the experiment rules, so the run cannot show what those would save.
- pi's `direct` arm has a temp-file copy of large results and a shell, which another harness's direct mode may not have.
- Under code mode a tool result reaches the model only as what the script returns, so input tokens are not like-for-like between arms. This is the quantity under test.
- One provider route (OpenRouter) and pi's default thinking level only.
- 5 samples per cell.

## Check

```bash
cd filesystems/runs/2026-12-19-code-mode-over-resources
node fixtures.mjs        # the answer key
node summarize.mjs       # scores runs/*/summary.json into results.json
node cells.mjs           # the per-cell table
```

This recomputes scores and medians from the committed trial summaries. It does not rerun the models, and the token counts in the summaries come from pi's session files, which are not committed.
