# MCP experiments

Measurements of Model Context Protocol extensions and drafts, and of the clients, harnesses and gateways that implement them. Each project has its own folder with its code, tasks, results and one Markdown file per experiment in `docs/experiments/`. Each recap opens with a diagram of its setup, comparisons and measurements. The card follows with a fixed table of what was compared, on what, how it was measured and how to check it, then the headline results and main limits. The setup, tables and full limits follow under `## Details`. [`docs/card-format.md`](docs/card-format.md) defines the format.

## Browse the lab

Browse [the experiment room](https://carbonbasedcontent.com/experiments/) or open [the offline room](room/index.html) from this checkout. Click the bookshelf for tool discovery, the workbench for client behavior, or the signal console for tasks and events. The inbox on the wall holds untested ideas. The card index includes every published experiment and survey. Filter it by topic, type, extension, harness, method, programmatic tool calling, model or review status, then search within what is left. The address keeps the filters, so a filtered list can be shared as a link. Results, limits and method rows work offline, with links back to the source files.

### Publish changes to the room

The [hosted room](https://carbonbasedcontent.com/experiments/) reads `cards.json` on `main`. The [agent index](https://carbonbasedcontent.com/experiments/llms.txt) redirects to the current `llms.txt` there. Changes to publication flags need only the usual push described below.

For changes to the interface or its fallback snapshot, run `node scripts/build-index.mjs --check --site` and `node --test scripts/*.test.mjs` from an up-to-date checkout of `main`. With Wrangler 4 signed in, run `wrangler deploy --dry-run`, then `wrangler deploy`. Wrangler repeats the check and stages only the room assets and published entries in `.room-site/`. Check the inbox, a filtered index and the agent link on the live site. The static Worker handles only `/experiments/*` on the apex and www. The agency homepage and the redirect from `/experiments` live in the separate agency site.

### Open it in Obsidian

Clone the repo, then choose "Open folder as vault" in [Obsidian](https://obsidian.md) and pick the repo folder. Each card's frontmatter shows up as properties and tags, so you can browse by topic, MCP extension or model in the tag pane. Search `tag:#model/haiku-5-5` for the cards that ran a model, or `["status":"not-reviewed"]` for the cards Ola has not read yet.

Open `Experiments.base` for a table of every card with its question, date and review status. Its views list the cards still to review, the cards by topic, and all cards with their extensions and models. The `Ideas` view lists questions nobody here has tested yet, in the [idea format](docs/idea-format.md).

The `On the site` checkbox is each card's `published` property. It decides whether the card shows in the hosted room and in `llms.txt`. After changing it, commit and push to `main`. The `Card index` workflow then rebuilds `cards.json`, `llms.txt` and `room/catalog.js` and commits them, so pull before the next push. The room shows the change a few minutes later. The offline room and `cards.json` keep every card.

The repo includes `.obsidian/app.json`, which makes new links relative Markdown links so they also work on GitHub. Your other Obsidian settings for the vault stay out of git.

### Find evidence and propose a run from an agent

Run `node scripts/experiments.mjs search --report "your question or discussion excerpt"` for a coverage assessment and the closest five cards. Each match includes the passage that retrieved it, the source and the card’s limits. Add `--all` to see the full list. Without `--report`, stdout is the original JSON array and stderr carries the coverage message. The room uses the same assessment and ranking within the selected collection.

Search weighs an experiment’s question, comparison, measurements and results. For a discussion with several sentences it also considers which parts earlier cards on the shortlist already cover. A verified match requires the recorded question, a comparison and a result on one card. Background links and proposed work can help locate related runs. A wording change can leave a direct test unverified. If named conditions are missing from the indexed setup and results, search identifies the gap and still returns nearby evidence.

A GitHub thread URL or `owner/repo#123` alone retrieves citations. The short form `repo#123` works when the catalog identifies a unique target. Paste the decision text to check what the experiments tested.

To propose a follow-up, read the closest runs and their limits. Supply JSON on standard input to `node scripts/experiments.mjs propose`. Required strings are `project`, `title`, `statement` (testable hypothesis), `context` (source discussion and pending decision), and `outcome` (what result would change the decision). Optional fields are `related` (an array of exact card paths returned by search) and `setup` (the comparison and measure). The command prints the exact issue title and Markdown body for review. To file the reviewed input, run the same command with `propose --submit` and an authenticated GitHub CLI. It opens a `hypothesis` issue in `olaservo/mcp-experiments`.

## Projects

- [Groups and progressive disclosure](progressive-disclosure/docs/results.md) — the complete experiment index, including plans and stopped pilots. [Data and traces](progressive-disclosure/docs/data-and-traces.md) links the supporting records and states access limits.
- [tasks-and-events](tasks-and-events/): the Tasks extension and the Events drafts on real Hugging Face Jobs, with fast-agent and a fork of the Hugging Face MCP server: what code written by the model does with a call that returns a task. Index: [`docs/results.md`](tasks-and-events/docs/results.md).
- [filesystems](filesystems/): agents reading files and large content that a server exposes as MCP Resources. The first run compares code mode with direct tool calls in pi. Index: [`docs/results.md`](filesystems/docs/results.md).
- [interceptors](interceptors/): clients that implement the draft Interceptors extension. The first run tests whether naming the failed citation in a block message stops the model blaming the wrong source. Index: [`docs/results.md`](interceptors/docs/results.md).
- [client-surveys](client-surveys/): what clients do where the specification leaves the choice to them, such as which tools they give the model for reading resources and how they limit a skills catalog. Each survey is a card and one row per client, in the [survey format](docs/survey-format.md).
- [server-survey](server-survey/): what 20 open source MCP servers put in `outputSchema`, `structuredContent` and `content`, read from their source code.

Run commands from inside a project folder. Each project keeps its own toolchain and its own `AGENTS.md`.

[`cards.json`](cards.json) lists every card in the repo with its rows, results, limits, raw data paths and Check commands, and every survey with its answers and client rows, and [`llms.txt`](llms.txt) links the published ones. Both are built from the card files by `node scripts/build-index.mjs`. On `main`, CI rebuilds and commits them. On other branches it fails when they are out of date.

## History

`progressive-disclosure/` came from [olaservo/mcp-progressive-disclosure-evals](https://github.com/olaservo/mcp-progressive-disclosure-evals) with its full history, so the commit hashes its cards cite resolve here. Those commits have the old layout, with the project at the root.
