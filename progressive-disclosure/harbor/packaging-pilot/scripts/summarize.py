"""Reads Harbor job folders into one row for each trial and prints the pilot's figures. Calls no model.

usage: python scripts/summarize.py runs/pilot-deepseek runs/pilot-glm [--rows rows.jsonl]
"""
import glob, json, os, sys
from datetime import datetime


def seconds(phase):
    if not phase or not phase.get("started_at") or not phase.get("finished_at"):
        return None
    f = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
    return round((f(phase["finished_at"]) - f(phase["started_at"])).total_seconds(), 1)


def trial_row(folder):
    result = json.load(open(os.path.join(folder, "result.json"), encoding="utf-8"))
    config = json.load(open(os.path.join(folder, "config.json"), encoding="utf-8"))
    checks_path = os.path.join(folder, "verifier", "checks.json")
    checks = json.load(open(checks_path, encoding="utf-8")) if os.path.exists(checks_path) else {}
    steps = []
    trajectory = os.path.join(folder, "agent", "trajectory.json")
    if os.path.exists(trajectory):
        steps = json.load(open(trajectory, encoding="utf-8")).get("steps", [])
    calls = [c for s in steps for c in (s.get("tool_calls") or [])]
    skill_reads = [(c.get("arguments") or {}).get("uri") for c in calls if c.get("function_name") == "read_mcp_skill"]
    agent = result.get("agent_result") or {}
    name = os.path.basename(folder.rstrip("/\\")).split("__")[0]
    task, arm = (name[:-9], "no-skill") if name.endswith("-no-skill") else (name[:-6], "skill")
    reward = ((result.get("verifier_result") or {}).get("rewards") or {}).get("reward")
    return {
        "trial": os.path.basename(folder.rstrip("/\\")),
        "job": os.path.basename(os.path.dirname(folder.rstrip("/\\"))),
        "model": ((config.get("agent") or {}).get("kwargs") or {}).get("fast_agent_model"),
        "task": task,
        "arm": arm,
        "passed": reward == 1.0,
        "repair": checks.get("repair"),
        "rule": checks.get("rule"),
        "exception": (result.get("exception_info") or {}).get("exception_type"),
        "skill_reads": skill_reads,
        "requests": sum(1 for s in steps if s.get("source") == "agent"),
        "tool_calls": len(calls),
        "input_tokens": agent.get("n_input_tokens"),
        "cached_input_tokens": agent.get("n_cache_tokens"),
        "output_tokens": agent.get("n_output_tokens"),
        "sandbox_start_s": seconds(result.get("environment_setup")),
        "agent_install_s": seconds(result.get("agent_setup")),
        "agent_s": seconds(result.get("agent_execution")),
        "verifier_s": seconds(result.get("verifier")),
    }


def main():
    args = sys.argv[1:]
    out = None
    if "--rows" in args:
        i = args.index("--rows"); out = args[i + 1]; del args[i:i + 2]
    rows = []
    for job in args:
        for result in sorted(glob.glob(os.path.join(job, "*", "result.json"))):
            rows.append(trial_row(os.path.dirname(result)))
    if out:
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            for row in rows:
                f.write(json.dumps(row) + "\n")
    median = lambda xs: sorted(xs)[len(xs) // 2] if xs else None
    print(f"{len(rows)} trials, {sum(1 for r in rows if r['exception'])} with an exception")
    print("model | task | arm | passed | repair | rule | loaded its skill | median requests | median input tokens | median agent s")
    keys = sorted({(r["model"], r["task"], r["arm"]) for r in rows})
    for model, task, arm in keys:
        g = [r for r in rows if (r["model"], r["task"], r["arm"]) == (model, task, arm)]
        n = len(g)
        loaded = sum(1 for r in g if r["skill_reads"])
        print(f"{model.split('/')[-1].split('?')[0]} | {task} | {arm} | {sum(r['passed'] for r in g)}/{n} | {sum(bool(r['repair']) for r in g)}/{n} | {sum(bool(r['rule']) for r in g)}/{n} | {loaded}/{n} | {median([r['requests'] for r in g])} | {median([r['input_tokens'] for r in g])} | {median([r['agent_s'] for r in g])}")
    for label, key in (("sandbox start", "sandbox_start_s"), ("agent install", "agent_install_s"), ("agent", "agent_s"), ("verifier", "verifier_s")):
        xs = [r[key] for r in rows if r[key] is not None]
        print(f"{label}: median {median(xs)} s, max {max(xs)} s")
    print("skill URIs read:", sorted({u for r in rows for u in r["skill_reads"]}))
    print("input tokens in all trials:", sum(r["input_tokens"] or 0 for r in rows), "output:", sum(r["output_tokens"] or 0 for r in rows))


if __name__ == "__main__":
    main()
