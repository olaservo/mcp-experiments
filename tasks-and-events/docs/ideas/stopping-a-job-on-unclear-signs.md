---
idea_format: 1
tags:
  - idea-card
  - topic/tasks-and-events
  - extension/tasks
date: 2026-12-23
status: not-reviewed
published: false
question: When a long job shows mixed signs of trouble, does an agent that can watch it stop the bad runs without also stopping the good ones?
---

# Stopping a job when the signs are unclear

Not reviewed yet. This is an untested idea, and nobody has checked it closely.

Closest run: [Plain coroutines with guidance](../experiments/2026-12-14-coroutines-with-guidance.md)

| | |
| :-- | :-- |
| Question | When a long job shows mixed signs of trouble, does an agent that can watch it stop the bad runs without also stopping the good ones? |
| Why it matters | Anyone who lets an agent look after training runs or other long jobs needs to know both how often it catches a bad run and how often it kills a good one. |
| What we know | In [Plain coroutines with guidance](../experiments/2026-12-14-coroutines-with-guidance.md), the request gave a fixed rule: cancel when the loss rises in two epochs in a row. With a handle to the job, 44 of 60 runs were stopped on time, and very few steady runs were cancelled. Its limits say that real runs are longer and their signs less clear. |
| Expected answer | With no fixed rule, agents stop more good runs, mostly early ones with a noisy loss. If they catch bad runs and rarely stop good ones, people can describe the goal and leave out the rule. |
| Rough setup | Replay recorded loss curves, some that recover and some that do not, so each agent sees the same run. Compare a fixed rule in the request with a plain request to stop the job if it is going wrong. Count bad runs stopped, good runs stopped and how long each took. |
| Not known yet | What counts as a bad run when the signs are mixed. That needs a rule set before any run, or people who judge the curves. Whether a replayed job is a fair stand-in for a live one. |
| Where it came from | The limits of [Plain coroutines with guidance](../experiments/2026-12-14-coroutines-with-guidance.md) |
