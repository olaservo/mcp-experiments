# Open-model agent run, 2026-11-12

[All experiments](../results.md) · [Terms](../terms.md)

## Card

| | |
| :-- | :-- |
| Question | What do group opens cost when the client cannot load tools mid-session and must re-send a longer `tools` list? Does a fixed tool set still finish the tasks? |
| Compared | Three [client designs](../terms.md#open-model-runs). Arm A sends all 237 schemas up front. Arm B starts with `list_groups`, `open_group` and `read_skill` against the rewritten groups server (`opt2-rec`), and appends a group's tools to `tools` when it opens. Arm C keeps those three plus `call_tool` fixed, and `open_group` returns the schemas as tool-result text. Each ran cold, with no cache shared between sessions, and again with the tool block shared. A probe of the chat templates' own paths for adding tools mid-session. |
| Catalog | The subset: 237 tools from 10 products of Cloudflare's API MCP server, plus five Cloudflare skills. Tool calls are dry runs that return the API request they would send, about 100 tokens. |
| Tasks and samples | 5 scenarios of 6 phases. A phase is one user turn that needs one or two tools from one group. 15 sessions per cell. The probe has no tasks. |
| Models | GLM-5.3 Flash and DeepSeek V4.1 Flash on Baseten (A, B, C), Qwen3.6 and Gemma 4 on DeepInfra (B, C), all through the Hugging Face router with thinking off. Sonnet 5.5 through Claude Code with the Groups plugin, as reference. |
| Measured | Phases done, valid arguments (passing the tool's input schema), tokens re-read after an open (prompt not read from cache), first-token time, cost |
| Versions | Tasks committed in `8d6e83f` before the runs. The runner changed after that, and the cold runs ran from an uncommitted tree. Results first committed in `227ce61`, the arm A reruns in `4f0a982`. |
| Plan | Predictions and decisions written before the runs, in a plan outside this repo |
| Check | `npm run agent:score -- results/agent/<file>.jsonl`. Add `--as-committed` for the rubric before the runs. Rerun on 2026-12-07: the card's figures reproduce. |
| Raw data | [`results/agent/`](../results-files.md#resultsagent) |

Results:

- Phases done, cold, of 90: DeepSeek 90, 87 and 90 and GLM 86, 88 and 81 in arms A, B and C.
- Median re-read after an open: arm B 3.0k tokens on DeepSeek and 6.8k on GLM, arm C 110 and 151.
- Arm B cost 1.34 times arm C on DeepSeek and 1.38 times on GLM over six phases. Cold arm A cost 3.9 and 5.2 times arm B.
- The chat templates' mid-session paths did not work as sent through the router.

Main limits:

- One catalog, four open models on two providers through one router, on one evening.
- The tasks and rubrics were written with the group listing and schemas in view. A rubric fix came after the results, and both scorings are committed.

## Details

The [Claude Code completion runs](2026-11-08-claude-code-completion.md) used Claude models through Claude Code, which defers tool loading. This run asks what groups cost when the client has no way to load tools mid-session, as the number of group opens in a session grows, and whether a client that keeps a fixed tool set still completes the tasks. The question came from the 2026-11-11 WG meeting.

## Setup

- `scripts/agent-tasks.ts`: five scenarios of six phases. A phase is one user turn that needs one or two tools from one group, and phase five returns to a group an earlier phase used, so a session opens five groups. The phases name no group and no tool. Each has a rubric over the tool calls and their arguments. Fable 5.2 wrote them with the subset's group listing and schemas in view. They were committed (`8d6e83f`) before the full runs. Only the rubrics' string-body handling changed after, as described below.
- `scripts/agent-run.ts` drives a model through the phases with its own loop, under three client designs. Arm A puts all 237 schemas of the flat Worker in `tools` from the first request. Arm B starts with `list_groups`, `open_group` and `read_skill` against `opt2-rec` and appends a group's tools to `tools` when it opens. Arm C keeps `tools` fixed at those three plus `call_tool(name, arguments)`, and `open_group` returns the schemas as tool-result text.
- Models: GLM-5.3 Flash and DeepSeek V4.1 Flash on Baseten, Qwen3.6 35B-A3B and Gemma 4 26B on DeepInfra, all through the Hugging Face router with thinking off, temperature 0.2 and streamed responses. Three samples per scenario, 15 sessions per cell. Arm A ran on the two Baseten models only.
- Reference: Claude Sonnet 5.5 through Claude Code with the mod against `opt2-rec`, scoped tools deferred, each phase a user turn in one process (`scripts/agent-ref.ts`).
- Cost is list price on 2026-11-12: GLM-5.3 Flash 0.15 USD per million input tokens, 0.03 cached, 0.50 output; DeepSeek V4.1 Flash 0.30, 0.007, 1.20; Qwen3.6 0.10, 0.10, 0.95; Gemma 0.07 with no cached price, 0.34.
- Full tables: `results/agent/2026-11-13-agent-summary.md`. The files are dated in UTC.

## The templates' mid-session paths did not work as sent

Both Baseten models' public chat templates can add tools after the first turn. GLM-5.3 Flash's template leaves out a tool marked `defer_loading` and renders it when a tool result carries a `tool_reference`. DeepSeek V4.1 Flash's template renders `tools` attached to a later system message. `scripts/agent-probe.ts` tried both on 2026-11-12, through the Hugging Face router to Baseten's chat completions endpoint (`results/agent/2026-11-13-agent-probe.txt`). The GLM endpoint rendered the 13 deferred schemas up front (4,455 prompt tokens against 234 without them) and answered a `tool_reference` tool result with HTTP 400. The DeepSeek endpoint accepted the system message and dropped its `tools` (407 prompt tokens against 4,726 with the tools resident), and the model called `open_group` again. So arm B re-sends a longer `tools` array. The 2026-11-19 probes [below](2026-11-19-deferred-loading.md) found that Baseten's endpoint does load tools mid-session in another request shape.

## Cold sessions need the session id in the tool block

Each session's system prompt starts with a unique id, which was meant to keep sessions from reading each other's cache. The first B and C runs showed cache reads on a session's first request and on tool blocks the session had not sent before. Both Baseten endpoints behave as if tools are rendered ahead of the system prompt, so sessions that send the same tool list share its cached block. The runs were repeated with the session id also at the end of the first tool's description. The tables below are those cold runs. The earlier runs are kept as the shared-tool-block condition (`-shared` files), which is how a batch of sessions with one tool list would run.

## Completion

Phases done, cold runs, 15 sessions of 6 phases per cell:

| Model | Arm A, all schemas up front | Arm B, tools appended on open | Arm C, fixed tool set | Valid arguments, A | Valid arguments, B | Valid arguments, C |
| :-- | --: | --: | --: | --: | --: | --: |
| DeepSeek V4.1 Flash | 90/90 | 87/90 | 90/90 | 99% | 98% | 98% |
| GLM-5.3 Flash | 86/90 | 88/90 | 81/90 | 95% | 96% | 99% |
| Qwen3.6 35B-A3B | | 85/90 | 84/90 | | 55% | 97% |
| Gemma 4 26B | | 49/90 | 64/90 | | 51% | 70% |
| Sonnet 5.5, Claude Code, deferred loading | | 90/90 | | | | |

- On the two Baseten models the three arms finished within seven phases of each other. With the shared-tool-block runs added, DeepSeek finished 177 of 180 phases in B and 178 in C, and GLM 173 and 168.
- Arm C's arguments passed the tool's input schema at least as often as arm B's on every model. Against arm A it was one point lower on DeepSeek and four higher on GLM. The prediction written before the runs was that a model reading schemas as text would produce arguments that do not validate. That did not happen.
- Qwen3.6 in arm B passed the request body as a JSON string on 69 of its 71 invalid calls. The server accepts a string body, and the rubrics were meant to. The rubric code committed before the runs only unescaped quotes, so a string body with spaces after its colons did not match, and Qwen3.6 scored 48 of 90 in arm B. The fix parses string bodies and was made after seeing the results. No other cell changes under it. `--as-committed` reproduces the committed scoring (`results/agent/2026-11-13-agent-summary-as-committed.md`).
- Gemma's misses are wrong field names (`allowedOrigins` for `allowed.origins`, `query` for `sql`). Two of its arm C sessions ended when the Hugging Face account ran out of credit and were run again the same night.
- Six of GLM's nine arm C misses are one session. It put the tool's `name` inside `arguments` on every `call_tool`, the loop answered that `call_tool` needs a name and an arguments object, and the model repeated the same call through all six phases. A client that accepted that shape or explained the error would likely have recovered it. Three of GLM's 15 arm C sessions had a `call_tool` error and none of DeepSeek's.
- The other misses on the Baseten models repeat: a URL-encoded key name (`config%3Amax_width`, GLM in arms A and C, and in arm B's shared run), a migration target without the bucket's EU jurisdiction (GLM, arm B), and the incremental-migration tools used for a bulk migration (DeepSeek, arm B).
- Sonnet finished 30 of 30 phases in a pilot on the flat server behind the host's tool search and 90 of 90 with groups. The plan was to tune the tasks until a hosted model landed at 60 to 80 percent. That was not done: the tools are dry runs that return no data, and the tasks were left as first written.

## Cache and cost after an open

Cold runs. Re-read tokens are the part of the previous request's prompt that the request did not get from cache.

| Model | Arm | Requests after an open | Median re-read tokens | Requests re-reading over half | Other requests | Median re-read tokens, other | Other requests re-reading over half | Median first token ms, after an open / other |
| :-- | :-- | --: | --: | --: | --: | --: | --: | --: |
| DeepSeek V4.1 Flash | B | 75 | 3.0k | 19 | 191 | 126 | 0 | 506 / 344 |
| DeepSeek V4.1 Flash | C | 78 | 110 | 1 | 200 | 141 | 0 | 442 / 347 |
| GLM-5.3 Flash | B | 75 | 6.8k | 39 | 211 | 91 | 13 | 1048 / 686 |
| GLM-5.3 Flash | C | 75 | 151 | 0 | 259 | 76 | 1 | 840 / 681 |
| Sonnet 5.5, Claude Code | deferred | 72 | 2 | 0 | 267 | 2 | 0 | |

- Arm B lost part of its cache at every open, and the loss grew with the session. On DeepSeek the earlier tool block stayed cached and what followed it was re-read: a median 1.5k tokens at the first open, then 2.4k, 3.2k, 3.8k and 5.4k at the fifth. On GLM the median at opens two to five was 6.8k to 9.2k, and 15 of those 60 requests re-read at least 90% of the previous prompt. The claim under test predicted cached tokens near zero after every open. The observed loss is the conversation and system prompt on DeepSeek, and more than that on GLM.
- Arm C kept its cache across opens: a median 110 and 151 tokens re-read. The Claude Code reference re-read a median 2 tokens after 72 opens and wrote a median 523 to cache.
- On GLM, 13 of the 75 requests that came second after an open also re-read over half of the previous prompt. No later request in arm B did, and arms A and C had one such request each in over 220. These misses follow the tool change and are part of arm B's cost. The shared runs had misses at every position, 37 of 218 requests in arm B and 24 of 235 in arm C.

Mean cumulative cost per session in USD through each phase:

| Model | Arm | Sessions | Phase 1 | Phase 2 | Phase 3 | Phase 4 | Phase 5 | Phase 6 | Input tokens not from cache, 6 phases |
| :-- | :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| DeepSeek V4.1 Flash | B | 15 | 0.0045 | 0.0079 | 0.0112 | 0.0151 | 0.0164 | 0.0223 | 58.1k |
| DeepSeek V4.1 Flash | C | 15 | 0.0041 | 0.0070 | 0.0090 | 0.0116 | 0.0132 | 0.0167 | 38.8k |
| GLM-5.3 Flash | B | 15 | 0.0036 | 0.0075 | 0.0117 | 0.0164 | 0.0182 | 0.0233 | 90.6k |
| GLM-5.3 Flash | C | 15 | 0.0024 | 0.0049 | 0.0077 | 0.0109 | 0.0129 | 0.0169 | 32.7k |
| DeepSeek V4.1 Flash | A | 15 | 0.0657 | 0.0703 | 0.0745 | 0.0795 | 0.0833 | 0.0871 | 212.6k |
| DeepSeek V4.1 Flash | A, shared tool block | 15 | 0.0063 | 0.0106 | 0.0146 | 0.0194 | 0.0231 | 0.0269 | 9.6k |
| GLM-5.3 Flash | A | 15 | 0.0436 | 0.0616 | 0.0760 | 0.0928 | 0.1073 | 0.1206 | 213.9k |
| GLM-5.3 Flash | A, shared tool block | 13 | 0.0317 | 0.0483 | 0.0626 | 0.0793 | 0.0937 | 0.1067 | 95.0k |
| Qwen3.6 35B-A3B | B | 15 | 0.0043 | 0.0116 | 0.0204 | 0.0311 | 0.0389 | 0.0532 | 182.2k |
| Qwen3.6 35B-A3B | C | 15 | 0.0042 | 0.0110 | 0.0185 | 0.0282 | 0.0372 | 0.0512 | 273.0k |
| Gemma 4 26B | B | 15 | 0.0018 | 0.0049 | 0.0083 | 0.0139 | 0.0169 | 0.0211 | 295.9k |
| Gemma 4 26B | C | 15 | 0.0027 | 0.0062 | 0.0111 | 0.0181 | 0.0246 | 0.0327 | 461.0k |
| Sonnet 5.5, Claude Code | deferred | 15 | 0.0419 | 0.0667 | 0.0929 | 0.1185 | 0.1399 | 0.1713 | 21.2k |

- Arm B cost 1.34 times arm C on DeepSeek and 1.38 times on GLM over six phases.
- Arm B's cumulative cost did not pass arm A's on either model in six turns with dry-run results. The [follow-up runs](2026-11-13-follow-up-runs.md) find where it does. A cold arm A session cost more after one phase (0.0657 USD on DeepSeek, 0.0436 on GLM) than arm B did after six (0.0223 and 0.0233). Over six phases cold arm A cost 3.9 times arm B on DeepSeek and 5.2 times on GLM. Each arm A request carried about 200k prompt tokens against about 20k in arm B.
- A cold arm A session pays for the tool block once. The first request was 203k prompt tokens on DeepSeek and 197k on GLM with none from cache, and took a median 3.9 and 5.7 seconds to the first token. Later requests read all but about 100 tokens of the previous prompt from cache, with a median 1.0 and 1.3 seconds to the first token, against 0.3 and 0.7 in arm B.
- With the tool block shared between sessions, arm A on DeepSeek cost 0.0269 USD over six phases, 1.2 times cold arm B, and stayed above it at every phase. DeepSeek's cached price is about 2% of its input price, and every shared session's first request read the tool block from cache. On GLM, whose cached price is a fifth of its input price, shared arm A cost 0.1067. Six of GLM's 15 shared sessions started with no cache read.
- The Hugging Face account answered HTTP 402 partway through the first arm A runs. Arm A was run again in full after a top-up, later the same night. The first attempt's rows are kept in `arm-a.jsonl`, and two GLM sessions of the shared run were not repeated.
- On DeepInfra the cache does not change the bill. Qwen3.6's cached price equals its input price, and Gemma reported no cache reads on any of its requests. There arm B and arm C differ by what they send: Gemma's arm C sessions sent 461k input tokens against 296k.
- In the shared runs, arm B on DeepSeek cost 0.0148 USD against arm C's 0.0158, since tool blocks other sessions had opened in the same order came from cache. On GLM the shared runs cost 0.0273 and 0.0195.

## Limits

- One catalog, the 237-tool subset, four open models on two providers through one router, on one evening. Fifteen sessions per cell, which are five scenarios run three times. Phases need one or two tools, and Sonnet completed all of them, so the set separates the open models only.
- The tasks and rubrics were written by a model with the group listing and schemas in view, which the held-out set avoided. The string-body fix to the rubric code was made after the results, and both scorings are committed.
- Arm A ran on the two Baseten models only, and ran after arms B and C, later the same night, once the account had credit again. Its shared-tool-block run on GLM has 13 complete sessions.
- Arm C's `call_tool` error message and its strictness about the wrapper shape are this loop's. One GLM session failed on them alone.
- Arm C gives up the provider's typed tool calling and puts every opened schema in the conversation, where it is paid for again on a provider with no cache. Arm B never unloads a group. A batched open was not run: the phases are separate user turns, so the model cannot know the later groups in its first turn.
- The B and C runs for the Baseten models ran side by side, and arm A ran beside other jobs, so first-token times share load. Any other change to the `tools` array mid-session, such as a `list_changed` refresh or connecting a server, would be expected to have the same cache effect as an open. That was not run.
- The reference is one Claude model on one host. Its sessions share the host's cached base prefix, as in round two.

The limits that apply to every run are in [the index](../results.md#limits).

## Check

`npm run agent:score -- results/agent/<file>.jsonl [more files]` scores the recorded requests without calling a model. Add `--as-committed` for the rubric as it was before the runs. Files in [`results/agent/`](../results-files.md#resultsagent).
