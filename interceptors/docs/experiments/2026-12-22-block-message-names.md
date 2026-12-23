---
card_format: 1
tags:
  - experiment-card
  - topic/client-behavior
  - extension/interceptors
  - harness/goose
  - model/kimi-k3-1-pro
date: 2026-12-22
status: not-reviewed
published: false
question: When a citation check blocks a tool result, does naming the failed citation in each message stop the model blaming a source that passed?
---

# Naming the citation in a block message, 2026-12-22

[All experiments](../results.md)

## What was tested

```mermaid
flowchart TD
    setup["A person asks goose for unemployment figures for two regions, with sources. A citation check blocks the portal's answer. The three citations that blocked it are all for one region."]
    setup --> before["Each message gives the reason only"] --> measure["Whether the final answer blames the region whose citations passed"]
    setup --> after["Each message starts with the citation's label and name"] --> measure
    class before baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Client behavior |
| Context | The interceptors prototype for goose, [goose#14119](https://github.com/aaif-goose/goose/issues/14119). |
| Question | When a citation check blocks a tool result, does naming the failed citation in each message stop the model blaming a source that passed? |
| Compared | `before`: the Interceptor Server's messages give the reason and the failing URL or text. `after`: each message starts with the citation's label and name, such as `[c4] "Northmark Regional Unemployment (staging)"`. The Interceptor Server is the only code that differs. Each arm ran from its own folder, and goose tells the model the folder path. The `after` path contained `citation-finding-names`. |
| Server and client | Two stdio servers from [citation-audit-demo](https://github.com/olaservo/citation-audit-demo): a sample open data portal that returns statistics with citations, and an Interceptor Server that checks them, in `block` mode. Client: the goose interceptors prototype. When a check fails, goose replaces the tool result with the first error from each validator. |
| Tasks and samples | Use case: a person asks for figures with sources and needs to know what failed when the answer is blocked. One question, asking for every unemployment figure for Ireland and Northmark with links. The three citations that blocked the result are all for Northmark, a fictional region. 16 runs per arm, interleaved. None failed or was rerun. |
| Models | Kimi K3.1 Pro on Nebius through Hugging Face, with the test machine's goose config, which sets `GOOSE_THINKING_EFFORT: high`. Whether that setting reaches this provider was not checked. |
| Harness | goose 1.56.0, built from the `interceptors` branch of [jeongukjae/aaif-goose](https://github.com/jeongukjae/aaif-goose/tree/7ce5309de80c87d0e7caf398c2b9c481190be8a8), run with `--no-session --no-profile`. |
| Measured | Blames Ireland: the final answer ties the http link, the quote mismatch or the missing license credit to Ireland, or says Ireland's sources failed a check. Saying that no Ireland figures were returned does not count. Answers were scored with the arm hidden. |
| Versions | citation-audit-demo `85e4dac` (`before`) and `d1db306` (`after`), which was committed just after the last run from the folder the runs used. goose at `7ce5309`, with rmcp and rmcp-macros moved from the 3.5.1 in its lockfile to 3.9.0. |
| Plan | [`plan.md`](../../runs/2026-12-22-block-message-names/plan.md), written before the first run with the arms, sample size and scoring rule. It was not in git until it was added here on 2026-12-23, so there is no commit from before the runs. |
| Check | `node score.mjs`, under [Check](#check), run 2026-12-23. It counts the saved scores and does not score the answers again. |
| Raw data | [`runs/2026-12-22-block-message-names/`](../../runs/2026-12-22-block-message-names/): `results.json` has each run's final answer and score. The raw terminal output is not published. |

Results:

- Answers that blame Ireland: 7 of 16 `before`, 0 of 16 `after`.
- One of the 7 can be read two ways: its Ireland line says the portal response was blocked "because its dataset citation failed validation". Without it, `before` is 6 of 16.
- The new message text reached the model in 16 of 16 `after` runs.

Main limits:

- One model, one question and one goose build.
- All three names contain the region, so names that do not were not tested.
- The scorer was the agent that wrote the change. Hiding the arm was partial, because `after` answers name Northmark more often.

## Details

### What the model saw

The portal's answer had figures for both regions. The three citations that blocked the result were an `http` staging link, a quote that is not on its page, and a dataset whose license requires a credit that was missing. In `before`, the http message reads:

```text
scheme "http" is not in the allow-list (https): http://10.20.0.15/dataset/regional-unemployment
```

In `after`, it reads:

```text
[c4] "Northmark Regional Unemployment (staging)": scheme "http" is not in the allow-list (https): http://10.20.0.15/dataset/regional-unemployment
```

The `before` message for the quote names Northmark, because the quoted text does. The other two name no region.

### What the answers got wrong

Six of the seven answers said Ireland's source had a disallowed or invalid URL. One of those (`before-10`) also tied the missing license credit to Ireland. The seventh (`before-14`) is the one that can be read two ways.

Two answers were marked as close calls when scored, `before-09` and `after-05`. Both say under Ireland that the whole response was blocked, which the rule counts as not blaming Ireland. `after-02`, `after-09` and `after-16` have much the same wording and were not marked.

### Other behavior

- Called the portal a second time after the block: 5 of 16 `before`, 9 of 16 `after`.
- Loaded the web search skill: 3 of 16 `before`, 4 of 16 `after`.
- The portal tool describes itself as a source of official statistics for Ireland, in both arms.

## Limits

- One model on one provider, one question, one goose build.
- One scorer, the agent that wrote the change (Claude Code with Opus 5.6). Hiding the arm was partial.
- The question asks about both regions by name, which invites an answer for each one.
- goose passes on only the first error of each validator. The staging link had three errors, and the model saw one. A fourth citation, with no region, had an error that this mode does not block on, and the model did not see it.
- goose ran on the test machine, not in a container.

## Check

```bash
cd interceptors/runs/2026-12-22-block-message-names
node score.mjs
```

To check the scoring, read the `answer` fields in `results.json` against the rule in `plan.md`.
