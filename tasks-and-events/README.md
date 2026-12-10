# Tasks and Events experiments

Measurements of the MCP Tasks extension and the Events drafts with a real workload: an agent in fast-agent starts a training job on Hugging Face Jobs through a fork of the Hugging Face MCP server, follows it, and reports its result or cancels it. The arms differ in how the agent learns about the job: by polling with tools, through Events, through a Task, or through a Task with an event stream attached.

Each file in `docs/experiments/` opens with a setup diagram and a card: what was compared, on which server, client and models, how it was measured and how to check it, then the headline results and main limits. The index is [`docs/results.md`](docs/results.md). The code and per-run summaries for each experiment are in `runs/`.
