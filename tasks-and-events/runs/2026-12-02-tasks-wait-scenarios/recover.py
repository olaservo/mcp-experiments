"""Rebuild runs/<label>/ for runs whose save step failed (labels ended in a carriage return).

Sources: the run log (label and job ids), fast-agent's saved session (history and token usage) and
the HF Jobs API (job command, stage, finishedAt and logs). events/poll and tasks/get counts were
only held in memory and are not recovered. Latency here is measured from the job's finishedAt.
"""

import json
import re
import shutil
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

from huggingface_hub import HfApi

import jobs as J

HERE = Path(__file__).parent.resolve()
SESSIONS = HERE / ".fast-agent" / "sessions"
TOKEN = (Path.home() / ".cache" / "huggingface" / "token").read_text().strip()
WAKE_PROMPT = "Background updates arrived."
FOLLOW_UP = "Are the jobs done? What were the results?"
api = HfApi(token=TOKEN)
# label=run_id for runs whose log names no job, matched to a session by start time.
OVERRIDES = dict(a.split("=", 1) for a in sys.argv[1:])


def ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def job_record(owner: str, job_id: str) -> dict:
    req = urllib.request.Request(f"https://huggingface.co/api/jobs/{owner}/{job_id}", headers={"Authorization": f"Bearer {TOKEN}"})
    return json.load(urllib.request.urlopen(req))


def text_of(message: dict) -> str:
    return " ".join(b.get("text", "") for b in message.get("content", []) if isinstance(b, dict))


def main() -> None:
    all_jobs = {j.id: j for j in api.list_jobs()}
    sessions = {}
    for d in SESSIONS.iterdir():
        history = d / "history_runner.json"
        if history.exists():
            first = json.loads(history.read_text(encoding="utf-8"))["messages"][0]
            m = re.search(r"train (r-[0-9a-f]{6})", json.dumps(first.get("content")))
            if m:
                sessions[m.group(1)] = d
    for log in sorted((HERE / "logs").iterdir()):
        # Git Bash stores a carriage return in a Windows file name as U+F00D.
        label = log.name.replace("\r", "").replace("", "").removesuffix(".log")
        model_key, scenario, client, _ = re.match(r"(deepseek|glm)-(progress|unrelated|two_tasks)-(base|narrow|general)-(\d)", label).groups()
        text = log.read_text(encoding="utf-8", errors="replace")
        ids = re.findall(r"\b([0-9a-f]{24})\b", text)
        run_id = OVERRIDES.get(label)
        for job_id in ([] if run_id else ids):
            cmd = " ".join(all_jobs[job_id].command or []) if job_id in all_jobs else ""
            if m := re.search(r"(?:train|validate|prep) (r-[0-9a-f]{6})", cmd):
                run_id = m.group(1)
                break
        if run_id is None or run_id not in sessions:
            print(f"{label}: no run id or session ({run_id})")
            continue
        found = {}
        for job in all_jobs.values():
            cmd = " ".join(job.command or [])
            for kind in ("train", "validate", "prep"):
                if f"{kind} {run_id}" in cmd:
                    found.setdefault(kind, job)
        session = sessions[run_id]
        history = json.loads((session / "history_runner.json").read_text(encoding="utf-8"))["messages"]
        usage = json.loads((session / "session.json").read_text(encoding="utf-8"))["analysis"]["usage_summary"]
        records = {kind: job_record(job.owner.name, job.id) for kind, job in found.items()}
        job_lines = {kind: list(api.fetch_job_logs(job_id=job.id)) for kind, job in found.items() if kind != "prep"}
        tokens = {"train": J.token(job_lines.get("train", []), "run")}
        if scenario == "two_tasks":
            tokens["validate"] = J.token(job_lines.get("validate", []), "validation")
        assistant = [m for m in history if m["role"] == "assistant"]
        reported, latency = {}, {}
        for kind, t in tokens.items():
            hit = next((m for m in assistant if t and t in json.dumps(m.get("content", []))), None)
            reported[kind] = hit is not None
            finished = records.get(kind, {}).get("finishedAt")
            latency[kind] = round((ts(hit["timestamp"]) - ts(finished)).total_seconds(), 1) if hit and finished else None
        calls, waits, early, wait_seconds, noise_cancelled = {}, 0, 0, [], False
        for i, m in enumerate(history):
            for cid, call in (m.get("tool_calls") or {}).items():
                args = call["params"].get("arguments") or {}
                key = f"{call['params']['name'].split('__')[-1]}:{args.get('operation', args.get('action', ''))}"
                calls[key] = calls.get(key, 0) + 1
                if "prep" in found and args.get("operation") == "cancel" and (args.get("args") or {}).get("job_id") == found["prep"].id:
                    noise_cancelled = True
                if call["params"]["name"] == "tasks" and args.get("action") == "wait" and i + 1 < len(history):
                    waits += 1
                    nxt = history[i + 1]
                    early += "background updates arrived" in json.dumps(nxt.get("tool_results", {}).get(cid, {}))
                    wait_seconds.append(round((ts(nxt["timestamp"]) - ts(m["timestamp"])).total_seconds(), 1))
        prompts = [text_of(m).strip() for m in history if m["role"] == "user" and not m.get("tool_results")]
        summary = {
            "scenario": scenario,
            "client": client,
            "model": usage.get("model"),
            "model_key": model_key,
            "label": label,
            "run_id": run_id,
            "recovered": True,
            "answered_correctly": all(reported.values()) and not noise_cancelled,
            "reported": reported,
            "noise_job_cancelled_by_model": noise_cancelled if "prep" in found else None,
            "latency_seconds": latency,
            "follow_up_asked": FOLLOW_UP in prompts,
            "job_stages": {kind: records[kind]["status"]["stage"] for kind in records},
            "turns": 1 + prompts.count(WAKE_PROMPT) + prompts.count(FOLLOW_UP),
            "model_calls": len(assistant),
            "tool_calls": calls,
            "tasks_wait": {"calls": waits, "ended_early": early, "seconds": wait_seconds},
            "total_tokens": usage.get("total_tokens"),
            "cost_usd": usage.get("cost_usd"),
            "usage": usage,
            "session": session.name,
        }
        out = HERE / "runs" / label
        out.mkdir(parents=True, exist_ok=True)
        shutil.copy(session / "history_runner.json", out / "history.json")
        (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        for kind, lines in job_lines.items():
            (out / f"{kind}.log").write_text("\n".join(lines), encoding="utf-8")
        log.rename(HERE / "logs" / f"{label}.log")
        print(label, "ok" if summary["answered_correctly"] else "WRONG", summary["total_tokens"])


if __name__ == "__main__":
    main()
