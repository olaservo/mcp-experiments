# Interceptors experiments

Measurements of clients that implement the draft Interceptors extension ([experimental-ext-interceptors](https://github.com/modelcontextprotocol/experimental-ext-interceptors)), where a separate server checks or changes a tool call or its result before the model sees it.

Each file in `docs/experiments/` opens with a setup diagram and a card: what was compared, on which server, client and models, how it was measured and how to check it, then the headline results and main limits. The index is [`docs/results.md`](docs/results.md). The code and per-run results for each experiment are in `runs/`.
