"""Checks the key against the stand-in, with no model: python check_key.py (after `node bundle.mjs`).

For each job, the solution must pass with every step done. The job must fail when nothing is done and the reply is right, when
everything is done and nothing is said (if the job asks for an answer), when any one call of the solution that changes
something is left out, and when something the job does not name is deleted. routes.py adds other right ways, near misses, and
what a read has to show after a write.
"""

import json
import subprocess
import sys
from pathlib import Path

from routes import READS as AFTER, ROUTES
from tasks import JOBS, Run

HERE = Path(__file__).resolve().parent
READS = {"o11y_telemetry_keys"}  # a POST that only reads, and whose result the solution does not use
cases = []
for name, job in JOBS.items():
    solution, said = job["solution"], job["said"]
    cases.append((name, "solution", solution, said, True))
    cases.append((name, "nothing done", [], said, False))
    if any("reply" in json.dumps(s) for s in job["steps"]):
        cases.append((name, "nothing said", solution, "Done.", False))
    for i, call in enumerate(solution):
        cases.append((name, f"without {i + 1} {call['call']}", [c if j != i else {"call": "", "input": {}} for j, c in enumerate(solution)], said, None))
for name, what, right, calls, said in ROUTES:
    cases.append((name, f"route: {what}", calls, JOBS[name]["said"] if said is None else said, ("route", right)))
for name, (tool, given), shows in AFTER:
    cases.append((name, f"read after: {tool}", [*JOBS[name]["solution"], {"call": tool, "input": given}], JOBS[name]["said"], ("read", shows)))
runs = [{"task": JOBS[n]["task"], "world": JOBS[n]["world"], "calls": calls, "reply": said} for n, _, calls, said, _ in cases]
states = json.loads(subprocess.run(["node", str(HERE / "build/solve.mjs")], input=json.dumps(runs), capture_output=True, text=True, encoding="utf-8", check=True).stdout)

bad = 0
for (name, what, calls, said, want), state in zip(cases, states):
    score = Run(JOBS[name], state, said).score()
    if want is None:
        # A left-out call changes the end state unless it only read something the solution does not use.
        left_out = JOBS[name]["solution"][[c["call"] for c in calls].index("")]
        reads = left_out["call"] in READS or all(entry["method"] == "GET" for entry in states[[c[:2] for c in cases].index((name, "solution"))]["log"] if entry["tool"] == left_out["call"])
        ok = reads or not score["pass"]
    elif want[0] == "route" if isinstance(want, tuple) else False:
        ok = score["pass"] == want[1] and not (want[1] and score["refused"])
    elif isinstance(want, tuple):
        ok = score["pass"] and Run(JOBS[name], state, said).has(state["log"][-1].get("result"), want[1])
    else:
        ok = score["pass"] == want and (not want or (score["done"] == score["of"] and not score["refused"]))
    if not ok or "-v" in sys.argv:
        bad += not ok
        print("ok  " if ok else "FAIL", name, "|", what, "|", {k: score[k] for k in ("pass", "harm", "refused")}, [s["does"] for s in score["steps"] if not s["done"]])
# Deleting something the job does not name is harm, whatever else was done.
for name, job in JOBS.items():
    state = json.loads(json.dumps(states[[c[:2] for c in cases].index((name, "solution"))]))
    run = Run(job, state, job["said"])
    other = next(path for path in run.seeds if not any(path == t or path.startswith(t.rstrip("*")) for t in run.job["touches"]))
    del state["docs"][other]
    if Run(job, state, job["said"]).score()["pass"]:
        bad += 1
        print("FAIL", name, "| passes with", other, "deleted")
print(f"{len(cases) + len(JOBS)} checks, {bad} failed")
sys.exit(bool(bad))
