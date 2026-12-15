# Tasks and Events: all experiments

[README](../README.md)

In run order. Each file opens with a card, and its Check section has the command that recomputes the figures from the summaries in `runs/`. Round 5 follows round 4.

| Date | Experiment | Question |
| :-- | :-- | :-- |
| 2026-12-06 | [Task event streams, round 4: detaching at once, and a task note in the tool text](experiments/2026-12-06-task-event-streams-round-4.md) | In code mode, does a call that detaches as soon as the task exists keep on-time cancels as high as a 30-second detach? Does `hf_jobs` text that is true about tasks change what the model writes, without losing on-time cancels, in code and in direct calls? |
| 2026-12-07 | [Task event streams, round 5: detach alone against stock fast-agent](experiments/2026-12-07-task-event-streams-round-5.md) | In code mode, does fast-agent's `ptc.nested_tasks: detach` on its own give more on-time cancels than stock fast-agent v0.10.80, which blocks a call from code until the task ends? |

## Planned

Cards written before any run, in the order they would run. Each moves to the table above when its runs are finished.

| Written | Experiment | Question |
| :-- | :-- | :-- |
| 2026-12-14 | [Telling code that a call may be long](experiments/2026-12-14-long-call-signals.md) | What makes a model handle a long call well: saying so in the tool description, or making the return type say it? |
| 2026-12-14 | [Plain coroutines with guidance](experiments/2026-12-14-coroutines-with-guidance.md) | If code gets only a plain coroutine for a long call, is the tool description enough, or does the host also have to explain how to work beside a pending call? |
| 2026-12-14 | [Telling code the shape of a result](experiments/2026-12-14-result-types-in-code.md) | What makes code read the right fields: the description, an output schema shown as text, or a checked return type? |
| 2026-12-14 | [Task handles in code](experiments/2026-12-14-task-handles-in-code.md) | Does declaring a task handle in the return type prevent errors, and does a handle do better than a guided coroutine? |
