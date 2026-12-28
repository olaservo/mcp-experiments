# Progressive disclosure data and traces

[Experiment index](results.md) · [Cards](experiments/) · [Earlier file names and replacements](results-files.md)

Use the **Raw data** row on each card for the records behind its results. Trial rows, judge scores and full message histories serve different purposes. Where a history is private, the public check can still count the recorded outcomes. It cannot repeat a judgment that required the original exchange.

The links below lead to the available data. A private dataset needs permission. For local-only material the project’s private **Experiment data and traces** note uses the same headings and links to the original folders. Private paths, account logs and saved settings stay outside this repository. A missing public trace link does not imply a full trace was saved.

## November

| Work | Data and trace coverage |
| :-- | :-- |
| Catalog, selection and workflow listings | [Token measurements](../results/tokens/) and [selection responses](../results/select/). Each selection is a single choice. |
| Claude Code completion | Redacted sessions and score summaries for [round one](../results/traces/traces-public/) and [round two](../results/traces/traces2-public/). |
| Deferral, loading, endpoint probes and caching | [Agent request rows](../results/agent/) and [file key](results-files.md#resultsagent). |
| Search, chained calls and additional servers | [Search](../results/search/), [workflow](../results/workflow/), [database](../results/db/) and [same-name server](../results/samename/) results. See [replacements](results-files.md#files-a-later-file-replaces) before pooling rows. |

## Bookshelf

[Original](experiments/2026-12-02-bookshelf-resources.md) · [Stock tools](experiments/2026-12-05-bookshelf-stock-tools.md) · [Groups versus Skills](experiments/2026-12-06-bookshelf-groups-and-skills.md)

[Trial summaries and judge files](../results/bookshelf/) include the December 5–6 reruns. [The key](results-files.md#resultsbookshelf) explains the suffixes. The [recount](../scripts/bookshelf-stock.py) does not need the original answers. They can quote licensed books and remain private. The stock reruns did not retain full message histories. Their recorded tool arguments are truncated. The no-instructions Groups trials appear in two cards.

## Groups as files

The [scripted observations](experiments/2026-12-05-groups-as-files.md#recorded-measurements) have an [offline check](../scripts/check-archive.py). The full report, driver, mount and demo server are local to the Filesystems experiment. No model ran, so there is no agent trace.

## Cloudflare

- [Setup pilots](experiments/2026-12-05-cloudflare-pilots.md) have [aggregate counts](../results/real/2026-12-05-pilot-batches.csv). The original batches and histories are private. They do not enter the full-run totals.
- [Full comparison](experiments/2026-12-06-cloudflare-real-api.md) has [six trial files](../results/real/) and [cleaned traces on Hugging Face](https://huggingface.co/datasets/olaservo/mcp-progressive-disclosure-cloudflare-traces) (private). [The exporter](../scripts/real-traces.py) produced the cleaned copies. The [full scorer](../scripts/real-summary.py) needs original histories. The [public recount](../scripts/check-archive.py) counts passes and legacy tool use directly.
- The later open requests use real calls. [Multi-step jobs](#multi-step-jobs) use a stand-in account.

## Packaging

[Packaging pilot](experiments/2026-12-18-packaging-pilot.md) · [Trial rows](../results/harbor/2026-12-18-packaging-pilot.jsonl) · [Image sources](../harbor/packaging-pilot/image/) · [Private build context](https://huggingface.co/datasets/olaservo/packaging-pilot-image-context). The job directories and trajectories are private. The card pins the image digest.

## Long results

- [Resource paging smoke checks](https://github.com/evalstate/fast-agent/pull/1180) used an e-book before the reader trials. The records are private and the smoke checks predate later fixes.
- [Reader pilot](experiments/2026-12-19-reader-tool-for-long-results.md) and [three-model comparison](experiments/2026-12-19-reader-tool-three-models.md) used a NASA handbook. [Pilot rows](../runs/2026-12-19-reader-tool/trials.jsonl) and [full round](../results/harbor/2026-12-19-reader-tool-three-models.jsonl) are here. The histories are private.
- The related [Filesystems code-mode comparison](../../filesystems/docs/experiments/2026-12-19-code-mode-over-resources.md) has [its own run folder](../../filesystems/runs/). It measures reading resources through code.

## Open requests

[Pilot](../results/open/pilot-one-sample.jsonl), [harder round](../results/open/harder-one-sample.jsonl) and [search probes](../results/open/) belong to the [first card](experiments/2026-12-23-open-requests-search-and-groups.md). The [code-fault card](experiments/2026-12-24-open-requests-code-faults.md) has [three samples](../results/open/code-three-samples.jsonl). Account snapshots, logs, histories and reading packets are private. Use counted rows, since the working folders contain rehearsals and retries.

## Manuals

[Written in Blood](experiments/2026-12-23-written-in-blood.md) includes [pre-pilot tests and the pilot](../results/written-in-blood/). [Server or source](experiments/2026-12-23-server-or-source.md) has [separate rows](../results/server-or-source/pilot.jsonl). The private copies include histories and preparation records. Public rows support the tallies. Checking what information a model saw requires the histories.

## House rules

All [database trial summaries](../results/house-rules/) have private histories. Keep these comparisons distinct.

| Card | Rows |
| :-- | :-- |
| [House rules](experiments/2026-12-24-house-rules.md) | [Pilot](../results/house-rules/2026-12-24-pilot.jsonl), [round](../results/house-rules/2026-12-24-round.jsonl), [lookup](../results/house-rules/2026-12-24-lookup-round.jsonl). The client name gave a hint. |
| [Rules with a downside](experiments/2026-12-24-rules-with-a-downside.md) | [Pilot only](../results/house-rules/2026-12-24-downside-pilot.jsonl). The full round was abandoned. |
| [One mechanism](experiments/2026-12-24-one-mechanism-for-groups-and-skills.md) | [Pilot](../results/house-rules/2026-12-24-one-mechanism-pilot.jsonl), [first round](../results/house-rules/2026-12-24-one-mechanism-round.jsonl), [second round](../results/house-rules/2026-12-25-one-mechanism-second-round.jsonl). Only the second round removed the client-name hint. |
| [Tool search with descriptions](experiments/2026-12-25-tool-search-with-descriptions.md) | [Round](../results/house-rules/2026-12-25-tool-search-with-descriptions.jsonl). This changes the client listing. |

## Multi-step jobs

[Card](experiments/2026-12-25-multi-step-jobs.md) · [Jobs and scorer](../harbor/multi-step-jobs/) · [Pilot as first scored](../results/multi-step-jobs/2026-12-25-pilot.jsonl) · [Round](../results/multi-step-jobs/2026-12-25-round.jsonl) · [Failure review](experiments/2026-12-25-multi-step-jobs.md#why-trials-failed).

The round file holds calls, outcomes and the number of distinct tools loaded. It omits the full list of loaded names. The failure categories come from reading the private histories. The field `notLoaded` records a call to an unloaded tool. It cannot identify a tool the model never found or called.
