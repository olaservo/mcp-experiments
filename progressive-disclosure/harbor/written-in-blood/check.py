"""Checks the tasks' files and runs their programs in the scorer container.

python check.py [task ...]      all tasks when none is named; add -v for the compiler's output
"""
import io, json, re, subprocess, sys, tarfile
from pathlib import Path

import scorer

here = Path(__file__).parent
args = [a for a in sys.argv[1:] if a != "-v"]; verbose = "-v" in sys.argv
tasks = [here / "tasks" / a for a in args] or sorted(p for p in (here / "tasks").iterdir() if p.is_dir())
bad = []
for t in tasks:
    for f in ("request.md", "reference.blood", "tests.blood", "meta.json"):
        if not (t / f).exists(): bad.append(f"{t.name}: {f} is missing")
    if not list((t / "wrong").glob("*.blood")): bad.append(f"{t.name}: no wrong programs")
    if (t / "meta.json").exists() and (t / "request.md").exists():
        m, req = json.loads((t / "meta.json").read_text(encoding="utf-8")), (t / "request.md").read_text(encoding="utf-8")
        for k in ("kind", "packages", "pages", "based_on", "why"):
            if k not in m: bad.append(f"{t.name}: meta.json has no {k}")
        for n in m.get("packages", []):
            if re.search(rf"\b{re.escape(n)}\b", req, re.I): bad.append(f"{t.name}: the request names the package {n}")
buf = io.BytesIO()
with tarfile.open(fileobj=buf, mode="w") as tar:
    for t in tasks:
        for p in [t / "reference.blood", t / "tests.blood", *(t / "wrong").glob("*.blood")]:
            if p.exists(): tar.add(p, f"{t.name}/{p.relative_to(t).as_posix()}")
p = subprocess.run(scorer.command(), input=buf.getvalue(), capture_output=True, timeout=600)
if p.returncode: bad.append("scorer: " + p.stderr.decode(errors="replace")[-600:])
for line in p.stdout.decode().splitlines():
    r = json.loads(line); want = "pass" if r["program"] == "reference" else "fail"
    print(f"{'ok ' if r['result'] == want else 'BAD'} {r['task']} / {r['program']}: {r['result']}, packages {r['packages']}")
    if r["result"] != want: bad.append(f"{r['task']} / {r['program']}: {r['result']}, wanted {want}")
    if verbose or r["result"] not in (want,): print("    " + r["output"].strip().replace("\n", "\n    "))
print("\n".join(bad)); print(f"{len(tasks)} tasks, {len(bad)} problems"); sys.exit(bool(bad))
