"""Export each counted run's fast-agent session as Codex JSONL and ATIF, clean it, and gather it with the run's files.

Usage (in WSL, with a fast-agent venv): python export_traces_cg.py OUT_DIR
EXP_DIR picks another run folder, such as round 5's.
Adapted from round 4's export_traces.py. A run's session is the one whose first message holds the run's id.
OUT_DIR/runs/<label>/ gets trace-codex.jsonl, trace-atif.json, summary.json, judged.json, labels.json, tools.json
and the job logs. Replaced attempts go to OUT_DIR/runs-replaced/. Cleaning replaces local paths. A trace that still
holds a key from the environment, the server's task secret, or a TRACE_FORBIDDEN string is not written.
"""

import json
import re
import os
import shutil
import subprocess
import sys
from pathlib import Path

E = Path(os.environ.get("EXP_DIR") or "/var/tmp/task-streams/exp/coroutines-with-guidance")
SESSIONS = E / ".fast-agent" / "sessions"
FAST_AGENT = Path(sys.executable).parent / "fast-agent"
PATHS = [(str(E), "<run>"), ("/var/tmp/task-streams", "<wsl>"),
         (str(Path.home()), "<home>")]
SECRET = Path("/var/tmp/task-streams/.task-secret")
FORBIDDEN = [v for v in (os.environ.get(k, "") for k in ("HF_TOKEN", "ANTHROPIC_API_KEY", "OPENAI_API_KEY")) if len(v) > 8]
FORBIDDEN += [SECRET.read_text().strip()] if SECRET.exists() else []
FORBIDDEN += [w for w in os.environ.get("TRACE_FORBIDDEN", "").split(",") if w]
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
    return re.sub(r"/mnt/c/Users/[^/\\\"\s]+", "<windows-home>", text)


def main() -> None:
    out = Path(sys.argv[1])
    firsts = sessions_by_run()
    problems = []
    for kind in (k for k in ("runs", "runs-replaced") if (E / k).is_dir()):
        for run in sorted((E / kind).iterdir()):
            if run.name.startswith(("pilot", "probe", "check")) or not (run / "summary.json").exists():
                continue
            run_id = json.loads((run / "summary.json").read_text())["run_id"]
            matches = [d for d, first in firsts.items() if run_id in first]
            if len(matches) != 1:
                problems.append(f"{run.name}: {len(matches)} sessions hold {run_id}")
                continue
            dest = out / kind / run.name
            dest.mkdir(parents=True, exist_ok=True)
            for fmt, name in (("codex", "trace-codex.jsonl"), ("atif", "trace-atif.json")):
                raw = out / "raw" / run.name / name
                subprocess.run([str(FAST_AGENT), "export", str(matches[0]), "--agent", "runner", "--format", fmt,
                                "-o", str(raw)], check=True, capture_output=True, cwd=E)
                text = clean(raw.read_text(encoding="utf-8"))
                left = [i for i, w in enumerate(FORBIDDEN) if w.lower() in text.lower()]
                if left:
                    problems.append(f"{run.name}/{name}: still holds forbidden string {left[0]}")
                    continue
                (dest / name).write_text(text, encoding="utf-8")
            for f in COPY + [p.name for p in run.glob("job-*.log")]:
                if (run / f).exists():
                    text = clean((run / f).read_text(encoding="utf-8", errors="replace"))
                    if any(w.lower() in text.lower() for w in FORBIDDEN):
                        problems.append(f"{run.name}/{f}: holds a forbidden string")
                        continue
                    (dest / f).write_text(text, encoding="utf-8")
            (dest / "session_id.txt").write_text(matches[0].name, encoding="utf-8")
    shutil.rmtree(out / "raw", ignore_errors=True)
    print("\n".join(problems) or "all clean", flush=True)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
