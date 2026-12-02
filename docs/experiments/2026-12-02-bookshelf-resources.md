# Book sections as resources, 2026-12-02

[All experiments](../results.md) · [Terms](../terms.md)

Every earlier run is on tools. This one serves a different primitive: book sections as MCP resources, read with `resources/read` from a local [personal-bookshelf](https://github.com/olaservo/personal-bookshelf) server. The tasks come from *MCP Engineering Handbook* by Peder Holdgaard Pedersen (Packt, 2026, ISBN 978-1-80602-583-1). The book text stays on the machine that ran the tasks. Anyone who owns the book can reproduce the run: see [Reproducing it](#reproducing-it).

The catalog is each book's contents resource, `book://<isbn>`. A unit is a chapter's opening or one of its top-level sections. A group is a chapter, or a piece of front matter that has no chapter number. A section's description is the server's: the section's first paragraph. A chapter opening's description is the bundle's chapter summary, written by Claude, and it is also the group's description.

| Catalog | Books | Groups | Units | Words in the flat listing |
| :-- | :-- | --: | --: | --: |
| Handbook | The Handbook | 15 | 124 | 4,751 |
| All | The Handbook, *Designing Data-Intensive Applications* (2nd ed.), *AI Agents with MCP*, *AI Agents: The Definitive Guide* | 56 | 344 | 26,943 |

Arms, on the Messages API with client tools only:

- `flat`: every unit's URI, title and description in the system prompt.
- `groups`: every group's name, title and description in the system prompt. `open_group` returns a group's units with their URIs and descriptions.
- `search`: the book titles in the system prompt. `search_sections` runs BM25 over unit titles and descriptions and returns five units unless the model passes `limit`, at most 20.

Every arm has `read_resource`, which returns a unit's text. The model is told to answer in at most 120 words and end with a "Sources:" line of URIs. Effort low, up to 10 requests per trial.

Tasks: Sonnet 5.5 read 39 sections, 3 from each of the 13 chapters, drawn with seed 1 after leaving out chapter openings, sections under 300 words, and summary, requirements and reference sections. For each it wrote a question in an engineer's words and a reference answer of at most 60 words. It was told not to reuse the section's heading, to avoid its distinctive terms where an everyday phrasing exists, and not to repeat a run of five or more of its words. The script checked runs of six words, and no question shares one with its section. A median of 6% of a question's terms, and at most 17%, appear in the title and description of its section. A second pass with Sonnet 5.5 listed up to four other units on the whole shelf that might answer each question, then read each one and kept those that do. 13 tasks have one to three such alternates, all in the Handbook. The questions and the URIs of their key and alternates are in [`tasks/bookshelf-tasks.json`](../../tasks/bookshelf-tasks.json), and the reference answers in [`tasks/bookshelf-references.json`](../../tasks/bookshelf-references.json). Two reference answers each repeated a run of 13 or 14 words from their section, over the 12-word limit in the book's bundle policy. One word in each was changed before publishing (`ch01-h1_22`, `ch09-h1_347`), after grading. The meaning is unchanged. The grader's reasons for `ch01-h1_22` repeated the same run in five rows of the `-judge.jsonl` files, edited the same way.

Scoring: "Read a key section" counts trials that read the key unit or an alternate. "Correct" and "Partial" are Sonnet 5.5's grade of the answer against the reference answer. "Cost" is the run's spend at list prices, from the request usage.

| Catalog | Arm | Model | Trials | Read a key section | First read was one | Correct | Partial | Reads | Opens or searches | Requests | Median input tokens | Cost |
| :-- | :-- | :-- | --: | --: | --: | --: | --: | --: | --: | --: | --: | --: |
| Handbook | flat | Haiku 5.5 | 117 | 96 | 74 | 100 | 14 | 2.6 | 0.0 | 2.0 | 34,000 | $0.31 |
| Handbook | groups | Haiku 5.5 | 117 | 89 | 63 | 92 | 23 | 2.7 | 1.8 | 3.6 | 28,502 | $0.29 |
| Handbook | search | Haiku 5.5 | 117 | 62 | 45 | 75 | 36 | 2.2 | 2.4 | 3.8 | 10,318 | $0.17 |
| All | flat | Haiku 5.5 | 117 | 90 | 61 | 91 | 25 | 2.9 | 0.0 | 2.1 | 143,186 | $0.85 |
| All | groups | Haiku 5.5 | 117 | 87 | 61 | 98 | 19 | 2.8 | 1.9 | 3.9 | 80,681 | $0.45 |
| All | search | Haiku 5.5 | 117 | 28 | 19 | 59 | 53 | 2.1 | 2.4 | 3.7 | 16,167 | $0.21 |
| Handbook | flat | Opus 5.5 | 39 | 38 | 28 | 36 | 3 | 1.4 | 0.0 | 2.3 | 29,554 | $3.80 |
| Handbook | groups | Opus 5.5 | 39 | 33 | 29 | 34 | 5 | 1.4 | 1.1 | 3.2 | 19,526 | $2.63 |
| Handbook | search | Opus 5.5 | 39 | 31 | 16 | 32 | 7 | 1.7 | 2.2 | 4.7 | 10,741 | $2.00 |
| All | flat | Opus 5.5 | 39 | 35 | 30 | 36 | 3 | 1.4 | 0.0 | 2.2 | 136,694 | $15.05 |
| All | groups | Opus 5.5 | 39 | 32 | 30 | 32 | 7 | 1.3 | 1.0 | 3.1 | 57,317 | $5.46 |
| All | search | Opus 5.5 | 39 | 21 | 11 | 27 | 9 | 2.0 | 2.5 | 5.1 | 15,389 | $2.37 |

Haiku ran 3 samples of each task and Opus 1. Reads, opens or searches, and requests are means per trial. Input tokens are summed over a trial's requests, cached or not.

The same cells compared task by task. Each task's correct answers in one arm minus the other, summed over the 39 tasks. The interval comes from 5,000 resamples of the tasks.

| Catalog | Model | Arms | Tasks better, worse, tied | Difference in correct answers | 95% interval |
| :-- | :-- | :-- | :-- | --: | :-- |
| Handbook | Haiku 5.5 | flat minus groups | 7, 4, 28 | 8 | -1 to 21 |
| Handbook | Haiku 5.5 | flat minus search | 16, 3, 20 | 25 | 10 to 41 |
| Handbook | Haiku 5.5 | groups minus search | 14, 6, 19 | 17 | 1 to 33 |
| All | Haiku 5.5 | flat minus groups | 3, 10, 26 | -7 | -17 to 4 |
| All | Haiku 5.5 | flat minus search | 16, 6, 17 | 32 | 16 to 49 |
| All | Haiku 5.5 | groups minus search | 17, 3, 19 | 39 | 23 to 57 |
| Handbook | Opus 5.5 | flat minus groups | 4, 2, 33 | 2 | -3 to 7 |
| Handbook | Opus 5.5 | flat minus search | 5, 1, 33 | 4 | 0 to 9 |
| Handbook | Opus 5.5 | groups minus search | 5, 3, 31 | 2 | -3 to 7 |
| All | Opus 5.5 | flat minus groups | 5, 1, 33 | 4 | 0 to 9 |
| All | Opus 5.5 | flat minus search | 10, 1, 28 | 9 | 4 to 16 |
| All | Opus 5.5 | groups minus search | 9, 4, 26 | 5 | -3 to 12 |

Where the trials that read no key section missed:

| Catalog | Arm | Model | Misses | Key never listed to the model | Listed, not read |
| :-- | :-- | :-- | --: | --: | --: |
| Handbook | flat | Haiku 5.5 | 21 | 0 | 21 |
| Handbook | groups | Haiku 5.5 | 28 | 25 | 3 |
| Handbook | search | Haiku 5.5 | 55 | 52 | 3 |
| All | flat | Haiku 5.5 | 27 | 0 | 27 |
| All | groups | Haiku 5.5 | 30 | 24 | 6 |
| All | search | Haiku 5.5 | 89 | 84 | 5 |
| Handbook | flat | Opus 5.5 | 1 | 0 | 1 |
| Handbook | groups | Opus 5.5 | 6 | 6 | 0 |
| Handbook | search | Opus 5.5 | 8 | 8 | 0 |
| All | flat | Opus 5.5 | 4 | 0 | 4 |
| All | groups | Opus 5.5 | 7 | 7 | 0 |
| All | search | Opus 5.5 | 18 | 17 | 1 |

"Listed" means in the system prompt for `flat`, and returned by `open_group` or `search_sections` for the other two.

- With the other three books added, Haiku read a unit from another book in 33 of 117 `flat` trials, 6 `groups` trials and 68 `search` trials. Opus did so in 10 `search` trials and no others.
- Opus opened one group in 76 of its 78 `groups` trials. Each of its `groups` misses opened only chapters that do not hold the key. Three of the six on the Handbook, and three of the seven on all four books, are tasks keyed to chapter 1.
- Haiku `flat` trials on the four-book catalog averaged 67k to 86k input tokens per request. Haiku 5.5's price is five times its base rate on a request over 100k prompt tokens, and the cost column applies that rate where it was reached.
- A trial that read a key section cited one in every row, so the runner's "Cited one" column repeats "Read a key section" and is left out here. 24 Haiku `search` trials cited units they had not read, taken from search results.

## fast-agent with the draft Groups extension

Run on 2026-12-02, Haiku 5.5 only, on the four-book shelf, 39 tasks with 3 samples each. The client is fast-agent from [olaservo/fast-agent](https://github.com/olaservo/fast-agent) branch `groups-extension`, which adds the extension's client side: it negotiates `io.modelcontextprotocol/groups`, and a `get_group` tool lists the server's top-level groups in its description and returns a fetched group's instructions, child groups, resources and tools. The server is personal-bookshelf branch `groups-extension`, whose `groups/list` returns the four books (each described by its skill's description), with chapters as nested groups and a chapter's sections as its resources. Started with `GROUPS_TOP=chapters`, it lists the 56 chapters at the top instead. [`scripts/bookshelf_fast_agent.py`](../../scripts/bookshelf_fast_agent.py) runs the trials. The instruction text, the `read_resource` tool and the 10-request limit match `bookshelf-run.ts`, and the bookshelf's own tools are filtered out. `fa-flat` does not negotiate groups and has the same 344-section listing as `flat`. The runs used fast-agent at `60981dd6f` (the thinking-off cell at `f9f559f4d`, which only adds a setting `read_resource` does not use) (fork `main` at upstream `f36f1095` plus that commit) and the bookshelf at `d8e0f5f`.

| Harness | Arm | Top-level listing | Read a key section | Correct, of 117 | Partial | Median input tokens | Cost |
| :-- | :-- | :-- | --: | --: | --: | --: | --: |
| `bookshelf-run.ts` | `flat` | 344 sections, system prompt | 90 | 91 | 25 | 143,186 | $0.85 |
| `bookshelf-run.ts` | `groups` | 56 chapters, system prompt | 87 | 98 | 19 | 80,681 | $0.45 |
| fast-agent | `fa-flat` | 344 sections, instruction | 83 | 86 | 29 | 141,162 | $0.34 |
| fast-agent | `fa-groups` | 4 books, `get_group` description | 70 | 74 | 39 | 34,810 | $0.33 |
| fast-agent | `fa-chapters` | 56 chapters, `get_group` description | 86 | 78 | 36 | 72,052 | $0.29 |

Task-paired differences in correct answers, with 95% intervals as above: `flat` minus `fa-flat` 5 (-5 to 18), `groups` minus `fa-groups` 24 (9 to 40), `groups` minus `fa-chapters` 20 (9 to 33), `fa-groups` minus `fa-chapters` -4 (-15 to 7).

- `fa-flat` is within the interval of `flat`, so the harness change alone does not show a difference on the flat listing.
- In `fa-groups`, 27 of the 47 trials that read no key section never opened the Handbook's group. Haiku opened *AI Agents with MCP* in 54 trials and the Handbook in 90. The book descriptions are the only text the model chooses from at the first step.
- With chapters at the top, `fa-chapters` read a key section about as often as `groups` (86 and 87 trials) but was graded correct less often. 18 of its trials read a key section and were graded partial or wrong, against 3 in `groups`.
- Thinking accounts for part of that. fast-agent sends `thinking: {type: "adaptive", display: "summarized"}` with effort low for Haiku 5.5, and `bookshelf-run.ts` sends effort low with no `thinking` field. Two more cells: `bookshelf-run.ts --thinking`, which sends the same thinking field, and fast-agent with `?reasoning=off`.

| Harness | Arm | Thinking | Read a key section | Correct, of 117 | Partial |
| :-- | :-- | :-- | --: | --: | --: |
| `bookshelf-run.ts` | `groups` | none sent | 87 | 98 | 19 |
| `bookshelf-run.ts` | `groups-thinking` | adaptive, summarized | 87 | 90 | 26 |
| fast-agent | `fa-chapters` | adaptive, summarized | 86 | 78 | 36 |
| fast-agent | `fa-chapters-off` | disabled | 75 | 75 | 41 |

`groups` minus `groups-thinking` is 8 (1 to 17). `fa-chapters` minus `fa-chapters-off` is 3 (-8 to 15). `groups-thinking` minus `fa-chapters` is 12 (2 to 23), so a difference remains with the thinking setting matched. Differences not tested: the chapter list sits in the system prompt with each chapter's title in `bookshelf-run.ts`, and in the `get_group` tool description without titles in fast-agent; fast-agent trials read fewer sections (2.4 per trial against 2.8); and fast-agent caps a tool result at 33,000 bytes for Haiku 5.5, which cuts the key section of one task, `ch06-h1_163` (61,375 bytes).
- Costs differ from `bookshelf-run.ts` at similar token counts because fast-agent places its own cache breakpoints.
- The grader is the same Sonnet 5.5 grader, with the same reference answers.

## Limits

- One task writer, Sonnet 5.5, which saw the section it wrote for. It was told to avoid the section's heading and first-paragraph wording, and the unit descriptions are those first paragraphs. That lowers the word overlap that `search` ranks on. `flat` and `groups` show the same descriptions to the model.
- The key is one section per task plus the alternates the second pass found. Answers graded correct came from trials that read no key section, in every cell. The grade and the read count measure different things.
- One grader, Sonnet 5.5, with no human check of its grades. It saw the question, the reference answer and the reply, not the sections. A reply that adds a contradicting claim is graded partial. Sonnet 5.5 also wrote the questions, the reference answers and the alternates, and both models under test are Claude models.
- No trial answered without reading. There is no closed-book arm, so how many questions a model answers from what it already knows is not measured. Answers graded correct came from trials that read no key section in every cell, 31 of the 89 such Haiku trials in four-book `search`.
- Alternates were proposed from the listing's descriptions, then checked against the section text. They are not symmetric: two tasks are each other's alternates, and one section is an alternate for three tasks.
- Every task comes from the Handbook. The other three books add units to the listing, not tasks.
- Three Opus `search` trials on the four-book catalog reached the 10-request limit. Two of them ended on a tool call with no answer and are graded wrong. One Haiku `search` trial on each catalog reached the limit.
- The runner sets automatic prompt caching on each request. A trial reused another trial's cached prefix only when the cache was warm, which depended on the order the parallel trials ran in. 50% to 75% of input tokens in each cell were cache reads, so the cost column reflects caching as it happened and not a controlled setting.
- Groups are the book's chapters. No other grouping was tried. Group descriptions are Claude-written chapter summaries and unit descriptions are the book's first paragraphs. No arm with generated section descriptions was run.
- Opus ran one sample per task, against three for Haiku, to stay within the run's budget.
- `search` is a local BM25 over titles and descriptions, not a vendor's tool search. The Messages API's tool search indexes only deferred tools.
- The model answers are not in the repository. 100 of the 966 repeat more than 12 words from a section, up to 28. They are in `.local.jsonl` files beside each trials file on the machine that ran them, so the grades of these runs can be checked by rerunning the trials and the grader, not by re-grading the stored answers.
- Five-task pilots of each arm on both models are in the same folder, labelled `pilot`, and are not in the tables.

The limits that apply to every run are in [the index](../results.md#limits).

## Reproducing it

You need your own DRM-free copy of each book, the bookshelf at a pinned commit, Node 24, and an Anthropic API key.

| Book | Publisher, format | ISBN | Source file sha256 | Needed for |
| :-- | :-- | :-- | :-- | :-- |
| *MCP Engineering Handbook* | Packt, tagged PDF | 978-1-80602-583-1 | `d0556d5eebd892e64e16281a6c30decde810f18ea1e346640c5d7390ac730cf4` | Both catalogs |
| *Designing Data-Intensive Applications* (2nd ed.) | O'Reilly, EPUB | 978-1-098-11906-5 | `5dc11eecec36195911f3ac63268e175375a428251e67194b7ab309af068d42f5` | `--books all` |
| *AI Agents with MCP* | O'Reilly, EPUB | 979-8-341-63955-3 | `43875d4c9cbe396c8df688dc58d2bf6a19820c40e14c86aa1480b2974408c2d1` | `--books all` |
| *AI Agents: The Definitive Guide* | O'Reilly, EPUB | 979-8-341-66693-1 | `c49c40c6279eb5784695268461911c8c44e272b5f8a80c6f99cfaa6b77e734cf` | `--books all` |

1. Clone [olaservo/personal-bookshelf](https://github.com/olaservo/personal-bookshelf) at `547c75d`, run `npm install`, and put the book files in its `books/`. The runs used its private predecessor at `1991a85`, which has the same code. The public commit moved one planning note out and changed docs.
2. Start a second server on port 3011 with its own `MEMORY_ROOT`, as in [`docs/running.md`](../running.md#bookshelf-run).
3. Any bookshelf script here compares the served catalog with [`tasks/bookshelf-catalog.json`](../../tasks/bookshelf-catalog.json), a hash of each unit's description and text, and prints `The catalog matches` or the units that differ. A different printing of a book, or a different loader, shows up there.
4. Run the arms and the grader with the commands in `docs/running.md`. The tasks and reference answers are fixed, so `bookshelf-tasks.ts` does not need to run. The runs in the tables, the pilots and the grading cost $37.97 at list prices, and writing the tasks $2.46.

## Check

`npx tsx scripts/bookshelf-run.ts --replay results/bookshelf/2026-12-02-{haiku,opus}-{handbook,all}-{flat,groups,search}.jsonl`, no model called. The fast-agent cells: `npx tsx scripts/bookshelf-run.ts --replay results/bookshelf/2026-12-02-haiku-all-{flat,groups}.jsonl results/bookshelf/2026-12-02-fast-agent-haiku-all-{flat,groups,chapters,chapters-off}.jsonl results/bookshelf/2026-12-02-haiku-all-groups-thinking.jsonl`. It reads each trials file's `-judge.jsonl` for the grades. Files in [`results/bookshelf/`](../results-files.md#resultsbookshelf).
