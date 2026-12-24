---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/groups
  - harness/fast-agent
date: 2026-12-23
status: planned
published: false
question: Does an agent find the right memory more often when memories are in groups by type and topic than with a search over all of them? When a memory is too short or out of date, does the agent follow its link to the original conversation?
---

# Groups for a memory server, 2026-12-23

[All experiments](../results.md) · [Terms](../terms.md)

## What was tested

```mermaid
flowchart TD
    setup["Someone who has used an assistant for months asks something that depends on an earlier conversation, and wants to be able to check the answer."]
    setup --> recall["A search tool over all memories"] --> measure["Is the answer right? Which memory and which turn of the conversation did the agent open? Requests and input tokens."]
    setup --> by_type["Memories in groups by type"] --> measure
    setup --> by_topic["Memories in groups by topic"] --> measure
    setup --> by_both["Groups by type and by topic, sharing memories"] --> measure
    setup --> by_both_no_links["As the last, with no links to the conversations"] --> measure
    class recall baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Context | Informs shared membership and resources in the draft [Groups extension](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/19), and how the [Open Memory Protocol](https://github.com/The-AI-Disclosures-Project/Open-Memory-Protocol) links a memory to a message, which is an [open discussion](https://github.com/The-AI-Disclosures-Project/Open-Memory-Protocol/discussions/21) there. |
| Question | Does an agent find the right memory more often when memories are in groups by type and topic than with a search over all of them? When a memory is too short or out of date, does the agent follow its link to the original conversation? |
| Compared | `recall`: the search tool that the protocol's runtime draft suggests. `by-type`, `by-topic` and `by-both`: memories as resources in groups. In `by-both` a memory is in a group of each kind. `by-both-no-links`: the same with no link from a memory to its conversation. Also `no-memory`, with no server, and `given`, with the turns that hold the answer in the prompt. |
| Catalog | One memory server for each question, with the memories of its chat history as resources, and the conversations as resources that memories link to. Reads are real. The number of memories is not decided. |
| Tasks and samples | The use case is a person who asks their assistant about something from an earlier conversation. Questions from LongMemEval, which marks the turns that hold each answer: preferences, facts that changed later, questions over several sessions, and questions with no answer in the history. How many, and samples of each, not decided. |
| Models | Not decided |
| Harness | fast-agent with the draft Groups client from our fork, in the container kit |
| Measured | The answer is right, by the data set's own scoring. By code: whether the agent opened the memory and the turn that are marked, used the current fact where it changed, and said so where there is no answer. Requests and input tokens. |
| Versions | Groups draft `dbbb549c`. Open Memory Protocol `4b6701b`, draft v0.6.1. fast-agent `a85045e46`. The rest are fixed before the pilot. |
| Plan | This card. The comparisons are under [Analysis](#analysis). No predictions yet. |
| Check | None yet |
| Raw data | None yet |

Results:

- Planned. No runs yet.

Main limits:

- A model of ours writes the memories, their types and their topics. A wrong type or topic hides a memory from groups and not from search.
- LongMemEval's conversations are made for the test and are from 2024, so a model may know them. `no-memory` checks for that.
- Both drafts can change. The protocol does not settle how to address a turn.

## Details

### Memories

- A memory is a Markdown resource in the protocol's shape. Its `tags` hold the type and the topic, since the protocol has no field for either.
- The link to a turn is the protocol's own: `{"rel": "supported_by", "type": "transcript", "target": "transcripts/<session>#turn-14"}`.
- A separate model writes the memories from each session. It does not see the questions.
- Some questions have to need a detail that the memory leaves out. Otherwise nothing is learned about the links.

### Clients that link a memory to its source

Mastra stores the range of messages behind each group of observations and has a tool that reads them back. This plan uses the same idea for each memory. Codex and Kilo Code keep a recap or digest of a session. A later run could add that level.

### Analysis

The unit is the question. Differences are paired by question.

1. `by-both` against `recall`, on right answers and on the marked memory being opened.
2. `by-both` against `by-both-no-links`, on questions whose memory leaves out the detail or is out of date.
3. `by-type` against `by-topic`.

A question that passes with `no-memory` is replaced.

### Not decided

- The types and topics.
- How many memories one group holds before it is split.
- Models, samples and the number of questions.

## Limits

- The main limits above.
- One client. Other clients show groups and resources to the model in other ways.
- Tool search is not an arm, because it finds tools and a memory is a resource.

## Check

None yet.
