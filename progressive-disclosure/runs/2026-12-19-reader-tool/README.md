# Reader tool for long results: runner

Card: [`docs/experiments/2026-12-19-reader-tool-for-long-results.md`](../../docs/experiments/2026-12-19-reader-tool-for-long-results.md).

## Builds

- Client: olaservo/fast-agent `exp/reader-tool` at `08962bb4`, a throwaway branch on `592d924a` (0.10.86 and evalstate/fast-agent#1180), with its venv from `uv sync`. `FAST_AGENT_READER_TOOL` picks the version: unset for `params`, or the reader tool's name.
- Server: `server.py`, on the MCP Python SDK in that venv (mcp 2.3.0), over stdio. Each trial starts its own.

## Files

- `server.py`: the handbook as resources, `get_logs` and `list_deployments`. Writes one line for each request it gets.
- `tasks.py`: the six questions, with keys computed from `data/`. `python tasks.py` prints them.
- `run_one.py`: one trial. `grid.sh`: every trial that has no result yet.
- `score.py`: every measure on the card. It makes no model call.
- `build_handbook.py` and `build_ops.py`: make the files in `data/`. The first needs pypdf and NASA's PDF, and checks the PDF's SHA-256.

## Running

On Linux, with `HF_TOKEN` set: `bash grid.sh <fast-agent worktree> runs`. Then `python score.py runs trials.jsonl`.

`python score.py trials.jsonl` prints the same tables from the saved rows.

## Data

`data/handbook.json` is text from the NASA Systems Engineering Handbook, NASA/SP-2016-6105 Rev 2 ([NTRS 20170001761](https://ntrs.nasa.gov/citations/20170001761)), which NASA lists as public with public use permitted. The logs, deployments and names are invented.
