"""Export each counted run's fast-agent session as Codex JSONL and ATIF, clean it, and gather it with the run's files.

Usage (in WSL, with a fast-agent venv): python export_traces_th.py OUT_DIR
EXP_DIR picks another run folder.
The previous experiment's export_traces_cg.py, run in worker processes, with replaced attempts named <label>-try1. A run's session is the one whose first message holds the run's id.
OUT_DIR/runs/<label>/ gets trace-codex.jsonl, trace-atif.json, summary.json, judged.json, labels.json, tools.json
and the job logs. Replaced attempts go to OUT_DIR/runs-replaced/. Cleaning replaces local paths, the signature in the server's task IDs
(shown to code in `typed`) and the nonce of other sandboxes in job listings. A trace that still
holds a key from the environment, the server's task secret, or a TRACE_FORBIDDEN string is not written.
"""

import contextlib
import io
import json
import re
import os
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

E = Path(os.environ.get("EXP_DIR") or "/var/tmp/task-streams/exp/task-handles-in-code")
SESSIONS = E / ".fast-agent" / "sessions"
PATHS = [(str(E), "<run>"), ("/var/tmp/task-streams", "<wsl>"),
         (str(Path.home()), "<home>")]
SECRET = Path("/var/tmp/task-streams/.task-secret")
FORBIDDEN = [v for v in (os.environ.get(k, "") for k in ("HF_TOKEN", "ANTHROPIC_API_KEY", "OPENAI_API_KEY")) if len(v) > 8]
FORBIDDEN += [SECRET.read_text().strip()] if SECRET.exists() else []
FORBIDDEN += [w for w in os.environ.get("TRACE_FORBIDDEN", "").split(",") if w]
SIGNATURE = re.compile(r"(?<![0-9a-f])([0-9a-f]{24})\.[A-Za-z0-9_-]{6,}")  # with or without the owner, and shortened by the model
NONCE = re.compile(r"(hf-sandbox-nonce\W{1,12})[0-9a-f]{16,}")
LEAK = re.compile(r"eyJ[\w-]{10,}\.eyJ[\w-]{10,}\.|\bhf_[A-Za-z]{30,}\b")
COPY = ["summary.json", "judged.json", "labels.json", "tools.json"]


def sessions_by_run() -> dict:
    out = {}
    for d in SESSIONS.iterdir():
        h = d / "history_runner.json"
        if h.exists():
            first = json.dumps(json.loads(h.read_text(encoding="utf-8"))["messages"][0].get("content"))
            out[d] = first
    return out


def clean(text: str) -> str:
    for path, label in PATHS:
        text = text.replace(path, label)
    text = NONCE.sub(r"\1<removed>", SIGNATURE.sub(r"\1.<signature>", text))
    return re.sub(r"/mnt/c/Users/[^/\\\"\s]+", "<windows-home>", text)


def held(text: str) -> bool:
    return any(w.lower() in text.lower() for w in FORBIDDEN) or bool(LEAK.search(text))


def export(job: tuple[str, Path, Path, Path]) -> list[str]:
    """Write one run's cleaned traces and files. Returns what went wrong."""
    kind, run, session, out = job
    from fast_agent.cli.commands.export import app  # the `fast-agent export` command

    os.chdir(E)
    problems = []
    name = run.name + ("-try1" if kind == "runs-replaced" else "")
    dest = out / kind / name
    dest.mkdir(parents=True, exist_ok=True)
    for fmt, file in (("codex", "trace-codex.jsonl"), ("atif", "trace-atif.json")):
        raw = out / "raw" / name / file
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            app([str(session), "--agent", "runner", "--format", fmt, "-o", str(raw)], standalone_mode=False)
        text = clean(raw.read_text(encoding="utf-8"))
        if held(text):
            problems.append(f"{name}/{file}: still holds a forbidden string")
            continue
        (dest / file).write_text(text, encoding="utf-8")
    for f in COPY + [p.name for p in run.glob("job-*.log")]:
        if (run / f).exists():
            text = clean((run / f).read_text(encoding="utf-8", errors="replace"))
            if held(text):
                problems.append(f"{name}/{f}: holds a forbidden string")
                continue
            (dest / f).write_text(text, encoding="utf-8")
    (dest / "session_id.txt").write_text(session.name, encoding="utf-8")
    return problems


def main() -> None:
    out = Path(sys.argv[1])
    firsts = sessions_by_run()
    problems, jobs = [], []
    for kind in (k for k in ("runs", "runs-replaced") if (E / k).is_dir()):
        for run in sorted((E / kind).iterdir()):
            if run.name.startswith(("pilot", "probe", "check")) or not (run / "summary.json").exists():
                continue
            run_id = json.loads((run / "summary.json").read_text())["run_id"]
            matches = [d for d, first in firsts.items() if run_id in first]
            if len(matches) == 1:
                jobs.append((kind, run, matches[0], out))
            else:
                problems.append(f"{run.name}: {len(matches)} sessions hold {run_id}")
    with ProcessPoolExecutor(6) as pool:
        for found in pool.map(export, jobs):
            problems += found
    shutil.rmtree(out / "raw", ignore_errors=True)
    print(len(jobs), "runs exported")
    print("\n".join(problems) or "all clean", flush=True)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
