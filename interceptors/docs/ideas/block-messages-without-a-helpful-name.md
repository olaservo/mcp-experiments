---
idea_format: 1
tags:
  - idea-card
  - topic/client-behavior
  - extension/interceptors
date: 2026-12-23
status: not-reviewed
published: false
question: When a check blocks a tool result, does naming the failed item still stop the model blaming the wrong one if the name says nothing about what it covers?
---

# Block messages when the name does not help

Not reviewed yet. This is an untested idea, and nobody has checked it closely.

Closest run: [Naming the citation in a block message](../experiments/2026-12-22-block-message-names.md)

| | |
| :-- | :-- |
| Question | When a check blocks a tool result, does naming the failed item still stop the model blaming the wrong one if the name says nothing about what it covers? |
| Why it matters | Someone who writes a checking server has to decide what to put in a message. If a plain ID is enough, the server can stay simple. If not, the message has to say what the item is about. |
| What we know | In [Naming the citation in a block message](../experiments/2026-12-22-block-message-names.md), answers that blamed the wrong region went from 7 of 16 to 0 of 16 once each message began with the source's label and name. All three names contained the region, so the name may have given the answer away. |
| Expected answer | A bare ID helps less than a name with the region in it, because the model has to match the ID to the blocked result, which it cannot see. If a bare ID does as well, saying that a specific item failed is what matters. |
| Rough setup | The same question and servers as the closest run, with three kinds of message: no name, an ID only, and a name that leaves out the region. Count the answers that blame a source that passed. Use at least two models. |
| Not known yet | Whether other clients pass the message to the model the way goose does. The closest run had one scorer, so this needs a second one. |
| Where it came from | The limits of [Naming the citation in a block message](../experiments/2026-12-22-block-message-names.md) |
