"""Tables from a folder of collected trials: python analyze.py <out folder of pilot.py>

For each model and version: passed, compiled, the needed packages' pages opened, calls, tokens and list price.
"""
import json, statistics, sys
from collections import defaultdict
from pathlib import Path

here = Path(__file__).parent
PRICE = {"DeepSeek": (0.05, 0.30), "glm": (1.2, 4.0)}  # dollars per million input and output tokens, no cache discount
meta = {p.parent.name: json.loads(p.read_text(encoding="utf-8")) for p in here.glob("tasks/*/meta.json")}
manuals = json.loads((here / "build/manuals.json").read_text(encoding="utf-8"))[0]["manuals"]
listed = {m["name"] for m in sorted(manuals, key=lambda m: m["name"])[:50]}  # fast-agent's limit for one server
folders = lambda task: {n.split(".")[0] for n in meta[task]["packages"]}

rows = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(Path(sys.argv[1]).glob("*/rows/*.json")) if not p.name.endswith((".history.json", ".surface.json"))]
rows = [r for r in rows if "version" in r]
cells = defaultdict(list)
for r in rows:
    need, pages = folders(r["task"]), {p["path"] for p in r.get("pages", []) if p["server"] == "blood"}
    r["found"] = all(any(p.startswith(f"pkg/{n}/") for p in pages) for n in need) if need else None
    r["elsewhere"] = sum(p["server"] != "blood" for p in r.get("pages", []))
    r["compiled"] = bool(r.get("rounds")) and r["rounds"][-1]["errors"] is None
    price = next(v for k, v in PRICE.items() if k in r["model"])
    r["cost"] = ((r.get("input_tokens") or 0) * price[0] + (r.get("output_tokens") or 0) * price[1]) / 1e6
    cells[r["model"].split("/")[-1][:24], r["version"]].append(r)

print(f"{'model':25}{'version':16}{'passed':>8}{'compiled':>10}{'found':>8}{'requests':>10}{'input':>10}{'output':>8}{'cost':>8}  errors")
for (model, version), rs in sorted(cells.items()):
    need = [r for r in rs if r["found"] is not None]
    middle = lambda key: int(statistics.median([r.get(key) or 0 for r in rs]))
    # The compiler arm has no server to log its pages, and it compiles its own program.
    found = f"{sum(r['found'] for r in need)}/{len(need)}" if version.startswith(("skills", "groups", "search")) else "-"
    compiled = "-" if version.startswith("compiler") else f"{sum(r['compiled'] for r in rs)}/{len(rs)}"
    print(f"{model:25}{version:16}{sum(r['correct'] for r in rs):>5}/{len(rs):<2}{compiled:>10}{found:>8}{middle('requests'):>10}{middle('input_tokens'):>10}{middle('output_tokens'):>8}{sum(r['cost'] for r in rs):>8.2f}  {[r['error'][:60] for r in rs if r.get('error')]}")
print("\nTask, whether skills lists its packages, and passes by version")
for task in sorted({r["task"] for r in rows}):
    where = "no package" if not folders(task) else "listed" if folders(task) <= listed else "not listed" if not folders(task) & listed else "partly"
    print(f"{task:18}{where:12}", {v: f"{sum(r['correct'] for r in x)}/{len(x)}" for v in sorted({r['version'] for r in rows}) if (x := [r for r in rows if r['task'] == task and r['version'] == v])})
print(f"\n{len(rows)} trials, ${sum(r['cost'] for r in rows):.2f} at list price")
