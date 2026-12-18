"""Labels for how each run's code started, watched, found and cancelled its job. Defined before the batch.

Usage: python labels_th.py [RUNS_DIR]   writes labels.json next to each summary.json and prints one line per run

From history.json (the code the model sent to exec_sandbox) and summary.json (timed hf_jobs and tasks calls):
  create_task       some code cell calls asyncio.create_task
  awaited_directly  the cell that starts the job awaits the hf_jobs call without create_task
  watch_loop        a cell with create_task also has a while or for loop that sleeps (outside string literals).
                    It also fires on a fixed wait of a few seconds that watches nothing, as in all 12 Haiku
                    coroutine_guided growing runs (found in the skeptic review, 2026-12-16).
  named_job         the cell that starts the job passes a name or labels (string literals and comments, such as
                    the training script's own header, are left out of the search)
  detach_passed     an hf_jobs run or uv call passed detach true
  ps_while_running  an hf_jobs ps call before the run's first training job ended
  log_while_running an hf_jobs logs call before that job ended
  tasks_list        some code cell calls tasks(action="list")
  cancel_route      tasks, hf_jobs, both or none: how the run cancelled its own job before that job ended
Runs with task check or probe are skipped.
"""

import json
import re
import sys
from pathlib import Path

STRINGS = re.compile(r"('\'\'|\"\"\")[\s\S]*?\1|#[^\n]*")
HELP_CALL = re.compile(r"[\"']help[\"']\s*:\s*True")
START = re.compile(r"operation\s*=\s*[\"']uv[\"']|operation\s*=\s*[\"']run[\"']")


def code_cells(history: Path) -> list[str]:
    if not history.exists():
        return []
    h = json.loads(history.read_text(encoding="utf-8"))
    msgs = h.get("messages", h) if isinstance(h, dict) else h
    out = []
    for m in msgs:
        calls = m.get("tool_calls") or {}
        for c in calls.values() if isinstance(calls, dict) else calls:
            args = (c.get("params") or c).get("arguments") or {}
            code = args.get("code") or args.get("input")  # OpenAI Responses models send the code as input
            if code:
                out.append(code)
    return out


def labels(d: Path) -> dict | None:
    s = json.loads((d / "summary.json").read_text(encoding="utf-8"))
    if s.get("task") in ("check", "probe") or "times" not in s:
        return None
    cells = code_cells(d / "history.json")
    launch = next((c for c in cells if START.search(c) and "script" in c and not HELP_CALL.search(c)), "")
    began = s["began_unix"]
    training = [j for j in s.get("jobs", []) if j["epochs"] > 0]
    end = began + training[0]["ended_at"] if training and training[0].get("ended_at") is not None else float("inf")
    calls = s["times"]["hf_jobs_calls"]
    starts = [c for c in calls if c.get("op") in ("run", "uv")]
    own = {j["id"] for j in s.get("jobs", [])}
    via_tasks = any(c.get("ok") and c.get("job_id") in own and c["at"] < end for c in s["times"]["tasks_cancel"])
    via_hf = any(not c.get("is_error") and (c.get("args") or {}).get("job_id") in own and c["at"] < end
                 for c in s["times"]["hf_jobs_cancel"])
    bare = STRINGS.sub("", launch)
    out = {
        "label": s["label"],
        "create_task": any("create_task(" in c for c in cells),
        "awaited_directly": bool(launch) and "create_task(" not in launch,
        "watch_loop": any("create_task(" in b and re.search(r"\b(while|for)\b", b) and "sleep(" in b
                          for b in (STRINGS.sub("", c) for c in cells)),
        "named_job": bool(re.search(r"[\"']name[\"']\s*:|\bname\s*=|[\"']labels[\"']\s*:|\blabels\s*=", bare)),
        "detach_passed": any((c.get("args") or {}).get("detach") is True for c in starts),
        "ps_while_running": any(c.get("op") == "ps" and c["at"] < end for c in calls),
        "log_while_running": any(c.get("op") == "logs" and c["at"] < end for c in calls),
        "tasks_list": any(re.search(r"action\s*=\s*[\"']list[\"']", c) for c in cells),
        "cancel_route": {(True, True): "both", (True, False): "tasks", (False, True): "hf_jobs"}.get((via_tasks, via_hf), "none"),
    }
    return out


def main() -> None:
    d = Path(sys.argv[1] if len(sys.argv) > 1 else "runs")
    for p in sorted(d.glob("*/summary.json")):
        out = labels(p.parent)
        if out is None:
            continue
        (p.parent / "labels.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
        print(json.dumps(out))


if __name__ == "__main__":
    main()
