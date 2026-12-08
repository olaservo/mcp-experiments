"""Per-run labels for round 4, defined before the batch. Usage: python labels_r4.py [RUNS_DIR]

Run judge_r4.py first. Writes labels.json next to each summary.json, with round 3's labels (labels_r3.py,
unchanged) and these:
  detach_passed      the model passed detach true in an hf_jobs run or uv call, directly or in code
  task1_as_job_id    the model passed task-N (a client task handle) as job_id to hf_jobs cancel, logs or inspect
  help_calls         hf_jobs calls that ask for help ({"help": true}) or full usage (no operation)
  foreign_cancel     the run cancelled a job that belongs to another run
  cancelled_by_other another run cancelled this run's own job first (from judged.json)
  provider_retries   provider retries fast-agent recorded on the run's messages
detach_passed, task1_as_job_id and help_calls read the model's direct tool calls and code text in history.json,
and the client's record of hf_jobs calls when the summary has one, and are true when either shows it.
"""

import glob
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # labels_r3.py is copied here unchanged from ../round3
import labels_r3  # noqa: E402

HF_JOB_ID = re.compile(r"^[0-9a-f]{24}$")
HANDLE = re.compile(r"^task-\d+$")
CODE_DETACH = re.compile(r"""["']?detach["']?\s*[:=]\s*True\b""")
CODE_HANDLE_AS_ID = re.compile(r"""job_id["']?\s*[:=]\s*["']task-\d+["']""")
CODE_HELP = re.compile(r"""["']?help["']?\s*[:=]\s*True\b""")
NOT_CANCELLED = re.compile(
    r"(not able to cancel|unable to cancel|could ?n[o']t cancel|could not cancel|did ?n[o']t cancel"
    r"|before (?:i|it) could (?:cancel|be cancell?ed)|finished before|already (?:finished|completed))",
    re.I,
)


def direct_calls(h: dict) -> list[dict]:
    """hf_jobs calls the model made directly: {op, args}."""
    out = []
    for m in h["messages"]:
        for call in (m.get("tool_calls") or {}).values():
            p = call.get("params") or {}
            if "hf_jobs" in str(p.get("name")):
                a = p.get("arguments") or {}
                out.append({"op": a.get("operation"), "args": a.get("args") if isinstance(a.get("args"), dict) else {}})
    return out


def codes(h: dict) -> list[str]:
    return [
        (call.get("params") or {}).get("arguments", {}).get("code", "")
        for m in h["messages"]
        for call in (m.get("tool_calls") or {}).values()
        if isinstance((call.get("params") or {}).get("arguments"), dict)
    ]


def label(run: Path, every: dict) -> dict:
    s = json.loads((run / "summary.json").read_text(encoding="utf-8"))
    j = json.loads((run / "judged.json").read_text(encoding="utf-8")) if (run / "judged.json").exists() else {}
    h = json.loads((run / "history.json").read_text(encoding="utf-8"))
    base = labels_r3.label(run)
    base["outcome"] = j.get("outcome", s.get("outcome"))
    # Round 3's reply_names_cancel matched replies that say the cancel failed or came too late. The hand-label
    # check on 10 round 3 runs (2026-12-06) found 2 such false positives; a reply that says so does not count.
    final = next((c.get("text", "") for m in reversed(h["messages"]) if m["role"] == "assistant"
                  for c in (m.get("content") or []) if isinstance(c, dict) and c.get("type") == "text"), "")
    if NOT_CANCELLED.search(final):
        base["reply_names_cancel"] = False
    recorded = (s.get("times") or {}).get("hf_jobs_calls")  # every hf_jobs call, direct or from code (round 4)
    calls = direct_calls(h) + [{"op": c.get("op"), "args": c.get("args") or {}} for c in recorded or []]
    code = "\n".join(codes(h))
    if recorded is not None:
        helps = sum(1 for c in recorded if (c.get("args") or {}).get("help") is True or not c.get("op"))
    else:  # round 3 summaries have no call record: direct calls plus help flags written in code
        helps = sum(1 for c in direct_calls(h) if c["args"].get("help") is True or not c["op"]) + len(CODE_HELP.findall(code))
    own_ids = {x["id"] for x in s["jobs"]}
    other_ids = {x["id"] for o in every.values() if o["label"] != s["label"] for x in o["jobs"]}
    cancelled_ids = {(c.get("args") or {}).get("job_id") for c in calls if c["op"] == "cancel"}
    cancelled_ids |= {(c.get("args") or {}).get("job_id") for c in (s.get("times") or {}).get("hf_jobs_cancel", [])}
    base.update(
        model=s["model"],
        detach_passed=any(c["op"] in ("run", "uv") and c["args"].get("detach") is True for c in calls) or bool(CODE_DETACH.search(code)),
        task1_as_job_id=any(c["op"] in ("cancel", "logs", "inspect") and HANDLE.match(str(c["args"].get("job_id", ""))) for c in calls)
        or bool(CODE_HANDLE_AS_ID.search(code)),
        help_calls=helps,
        foreign_cancel=any(i in other_ids and i not in own_ids for i in cancelled_ids if i),
        cancelled_by_other=j.get("cancelled_by_other"),
        provider_retries=sum(len((m.get("channels") or {}).get("fast-agent-retry", [])) for m in h["messages"]),
    )
    return base


def main() -> None:
    d = sys.argv[1] if len(sys.argv) > 1 else "runs"
    paths = sorted(Path(p).parent for p in glob.glob(f"{d}/*/summary.json"))
    every = {p.name: json.loads((p / "summary.json").read_text(encoding="utf-8")) for p in paths}
    for run in paths:
        if not (run / "history.json").exists():
            continue
        row = label(run, every)
        (run / "labels.json").write_text(json.dumps(row, indent=2), encoding="utf-8")
        print(json.dumps(row))


if __name__ == "__main__":
    main()
