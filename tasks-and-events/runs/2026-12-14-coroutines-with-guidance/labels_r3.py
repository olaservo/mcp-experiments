"""Per-run strategy labels for round 3, defined before the batch. Usage: python labels_r3.py [RUNS_DIR]

Reads each run's history.json and summary.json and writes labels.json next to them. Labels:
  concurrent_monitor   a code cell starts the hf_jobs uv call with asyncio.create_task or gather
  shape_error          code reads logs, lines, logs_finished or finished directly from a variable that holds an
                       hf_jobs result (assigned from an awaited hf_jobs call), skipping outcome
  printed_logs_first   a logs result was shown to the model before the first cell that polls logs in a loop
  subscribed           code called events(action="subscribe")
  woken                the model ended a turn and was woken by a background update
  used_run_label       code searched job listings for the run id or the exp_run label
  spanning_cell        a code cell was running when the second-rise eval line printed and returned after
                       the on-time window closed (one epoch plus 30 seconds after that line)
  cancelled_in_cell    the cancel call was made while a code cell was running (the code cancelled)
  events_before_cancel event items that reached the client between the second rise and the cancel
  cancel_latency_client seconds from the second-rise eval line to the client's first cancel call
  reply_names_cancel   the final reply mentions cancelling and the epoch of the second rise or the next one
"""

import glob
import json
import re
import sys
from datetime import datetime
from pathlib import Path

COMPLETED = re.compile(r"completed in ([\d.]+)s")
RESULT_VAR = re.compile(r"^\s*(\w+)\s*=\s*await\b.*\bhf_\w*jobs\(", re.M)
POLL_CALL = re.compile(r"operation\s*=\s*['\"](logs|ps|inspect)['\"]")


def poll_loop(code: str) -> bool:
    """A while or for loop whose body (the next 40 lines) calls hf_jobs logs, ps or inspect."""
    lines = code.splitlines()
    for i, line in enumerate(lines):
        if re.match(r"\s*(async\s+)?(while|for)\b", line):
            if any(POLL_CALL.search(body) for body in lines[i + 1 : i + 41]):
                return True
    return False


MONITOR = re.compile(r"(create_task|gather)\((?:(?!\n\s*\n).){0,400}?operation\s*=\s*['\"]uv", re.S)


def shape_error(code: str) -> bool:
    for var in set(RESULT_VAR.findall(code)):
        if re.search(rf"""\b{var}(\.get\(\s*|\[\s*)["'](logs|lines|logs_finished|finished)["']""", code):
            return True
    return False


def unix(ts: str) -> float:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()


def cells(history: dict) -> list[dict]:
    """Code cells with code, start and end time (Unix) and result text."""
    out, pending = [], {}
    for m in history["messages"]:
        for key, call in (m.get("tool_calls") or {}).items():
            pending[key] = call["params"]["arguments"].get("code", "")
        for key, result in (m.get("tool_results") or {}).items():
            text = " ".join(c.get("text", "") for c in result.get("content", []) if isinstance(c, dict))
            end = unix(m["timestamp"]) if m.get("timestamp") else None
            took = COMPLETED.search(text)
            start = end - float(took.group(1)) if (took and end) else None
            out.append({"code": pending.pop(key, ""), "start": start, "end": end, "result": text})
    out += [{"code": code, "start": None, "end": None, "result": ""} for code in pending.values()]  # no result
    return out


def label(run: Path) -> dict:
    s = json.loads((run / "summary.json").read_text(encoding="utf-8"))
    if (run / "rescore.json").exists():
        s["outcome"] = json.loads((run / "rescore.json").read_text(encoding="utf-8"))["outcome"]
    h = json.loads((run / "history.json").read_text(encoding="utf-8"))
    cs = cells(h)
    codes = [c["code"] for c in cs]
    first_loop = next(
        (i for i, c in enumerate(codes) if "logs" in c and re.search(r"\b(while|for)\b", c) and "hf_jobs" in c), None
    )
    shown = any(
        re.search(r"""['"]kind['"]:\s*['"]logs['"]""", c["result"]) for c in (cs[:first_loop] if first_loop is not None else cs)
    )
    shape = any(shape_error(code) for code in codes)
    times = s.get("times") or {}
    cancels = sorted(x["at"] for x in times.get("hf_jobs_cancel", []) + times.get("tasks_cancel", []))
    job = next((j for j in s["jobs"] if j.get("second_rise_epoch") is not None), None)
    began = s.get("began_unix") or unix(next(m["timestamp"] for m in h["messages"] if m.get("timestamp")))
    rise = (began + job["second_rise_at"]) if job and job.get("second_rise_at") is not None else None
    window = None
    if rise is not None:
        secs = job["epoch_seconds"][-3:] or [60]
        window = rise + max(secs) + 30
    first_cancel = next((t for t in cancels if rise is None or t >= rise - 1), None)
    spanning = bool(
        rise is not None
        and any(c["start"] is not None and c["start"] <= rise and c["end"] > window for c in cs)
        or any(c["end"] is None for c in cs)  # a cell that never returned
    )
    in_cell = bool(first_cancel and any(c["start"] is not None and c["start"] <= first_cancel <= c["end"] for c in cs))
    events = [e["at"] for e in times.get("events", [])]
    replies = [
        c.get("text", "")
        for m in h["messages"]
        if m["role"] == "assistant"
        for c in (m.get("content") or [])
        if isinstance(c, dict) and c.get("type") == "text"
    ]
    final = replies[-1] if replies else ""
    epochs = {job["second_rise_epoch"], job["second_rise_epoch"] + 1} if job else set()
    names = bool(re.search(r"cancel", final, re.I)) and any(re.search(rf"\bepoch\s*{e}\b|\b{e}\s*/\s*12\b", final, re.I) for e in epochs)
    return {
        "label": s["label"],
        "arm": s["arm"],
        "schedule": s["schedule"],
        "outcome": s["outcome"],
        "concurrent_monitor": any(MONITOR.search(c) and poll_loop(c) for c in codes),
        "shape_error": shape,
        "printed_logs_first": shown if first_loop is not None else None,
        "subscribed": any(re.search(r"""action\s*=\s*["']subscribe["']""", c) for c in codes),
        "woken": (s.get("counters") or {}).get("wakes", 0) > 0,
        "used_run_label": any(s["run_id"] in c or "exp_run" in c for c in codes[1:] if "print(\"run " not in c),
        "spanning_cell": spanning,
        "cancelled_in_cell": in_cell,
        "events_before_cancel": sum(1 for e in events if rise is not None and rise <= e <= (first_cancel or float("inf"))),
        "cancel_latency_client": round(first_cancel - rise) if (first_cancel and rise) else None,
        "reply_names_cancel": names,
    }


def main() -> None:
    d = sys.argv[1] if len(sys.argv) > 1 else "runs"
    rows = []
    for run in sorted(Path(p).parent for p in glob.glob(f"{d}/*/summary.json")):
        row = label(run)
        (run / "labels.json").write_text(json.dumps(row, indent=2), encoding="utf-8")
        rows.append(row)
        print(json.dumps(row))


if __name__ == "__main__":
    main()
