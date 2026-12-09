# MCP experiments

Measurements of Model Context Protocol extensions and drafts, and of the clients, harnesses and gateways that implement them. Each project has its own folder with its code, tasks, results and one Markdown file per experiment in `docs/experiments/`. Each experiment file opens with a card: a fixed table of what was compared, on what, how it was measured and how to check it, then the headline results and main limits. The setup, tables and full limits follow under `## Details`.

## Projects

- [progressive-disclosure](progressive-disclosure/): the working group's draft Groups extension against flat tool lists, host tool search and Skills over MCP, mostly on Cloudflare's API MCP server. Index: [`docs/results.md`](progressive-disclosure/docs/results.md).
- [tasks-and-events](tasks-and-events/): the Tasks extension and the Events drafts on real Hugging Face Jobs, with fast-agent and a fork of the Hugging Face MCP server: polling against Events and Tasks, `tasks wait`, and task event streams with and without programmatic tool calling. Index: [`docs/results.md`](tasks-and-events/docs/results.md).

Run commands from inside a project folder. Each project keeps its own toolchain and its own `AGENTS.md`.

[`cards.json`](cards.json) lists every card in the repo with its rows, results, limits, raw data paths and Check commands, and [`llms.txt`](llms.txt) links every experiment file. Both are built from the card files by `node scripts/build-index.mjs`. CI fails when they are out of date.

## History

`progressive-disclosure/` came from [olaservo/mcp-progressive-disclosure-evals](https://github.com/olaservo/mcp-progressive-disclosure-evals) with its full history, so the commit hashes its cards cite resolve here. Those commits have the old layout, with the project at the root.
