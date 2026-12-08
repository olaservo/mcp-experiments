# Tasks and Events: all experiments

[README](../README.md)

In run order. Each file opens with a card, and its Check section has the command that recomputes the figures from the summaries in `runs/`. Rounds 2 to 5 of the task event streams each follow the round before.

| Date | Experiment | Question |
| :-- | :-- | :-- |
| 2026-12-02 | [Tasks arm on HF jobs](experiments/2026-12-02-tasks-arm-hf-jobs.md) | An agent watches a training job on HF Jobs and must cancel it if the loss diverges. What do Tasks, and Tasks with a draft `eventSource`, change against polling with tools and against Events? |
| 2026-12-02 | [Tasks wait scenarios](experiments/2026-12-02-tasks-wait-scenarios.md) | In cases where not every update matters, what does it cost when fast-agent's `tasks wait` returns early on any background update, against returning only on the waited task's events and against no early return? |
| 2026-12-05 | [Task event streams, round 1](experiments/2026-12-05-task-event-streams-round-1.md) | Does the agent cancel a diverging training job in time, and report a finished job's result, when the job is a task with an event stream picked by the server or by the model, or is called from code? |
| 2026-12-05 | [Task event streams, round 2: programmatic tool calling and Tasks](experiments/2026-12-05-task-event-streams-round-2.md) | Under programmatic tool calling, does an agent cancel a diverging training job in time when a tool call from code blocks until the task ends, is said to block, detaches, or opts out of Tasks? |
| 2026-12-05 | [Task event streams, round 3: code mode with Tasks](experiments/2026-12-05-task-event-streams-round-3.md) | When a training job comes back as an MCP task with an event stream, how often does an agent in code mode cancel it in time, under each client setting and hint? |
| 2026-12-06 | [Task event streams, round 4: detaching at once, and a task note in the tool text](experiments/2026-12-06-task-event-streams-round-4.md) | In code mode, does a call that detaches as soon as the task exists keep on-time cancels as high as a 30-second detach? Does `hf_jobs` text that is true about tasks change what the model writes, without losing on-time cancels, in code and in direct calls? |
| 2026-12-07 | [Task event streams, round 5: detach alone against stock fast-agent](experiments/2026-12-07-task-event-streams-round-5.md) | In code mode, does fast-agent's `ptc.nested_tasks: detach` on its own give more on-time cancels than stock fast-agent v0.10.80, which blocks a call from code until the task ends? |
