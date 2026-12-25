"""Writes the trials marked for reading as packets that do not name the arm. Calls no model and no account.

  python harbor/open-requests/packets.py <out folder> <score.json> [<score.json> ...]
  python harbor/open-requests/packets.py --all <out folder> <rows folder>
  python harbor/open-requests/packets.py --answers <out folder> <rows folder> <verdicts.json>

The second form is for the card's second rule: every trial with tools, one file per task with its attempts, and the
writes each attempt made, without the tool names. The third is for the reading of the final answers: each answer with the
changes the second rule labelled `harm` or `extra`, without the label.

Each packet holds what the card's rule for reading allows: the problems, the checks' verdicts, the changes, and the old
and new code of the changed Workers. Packets are numbered in an order drawn from the trial names. key.json, which maps
numbers to trials, goes beside the packets folder and is not given to the reader.
"""

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASKS = {t["id"]: t for f in ("open-requests", "open-requests-hidden", "open-requests-code", "open-fixture") for t in json.loads((ROOT / f"tasks/{f}.json").read_text(encoding="utf-8"))}


def planted_code(task: dict, worker: str, part: str) -> str | None:
    """The module as the seed uploaded it. The last upload wins."""
    found = None
    for call in task["seed"]:
        if re.search(rf"/workers/scripts/{re.escape(worker)}(/|\?|$)", call["path"]) and isinstance(call.get("body"), dict):
            for p in call["body"].get("parts", []):
                if p["name"] == part or p.get("filename") == part:
                    found = p["value"]
    return found


def read_all(out: Path, rows: Path) -> None:
    (out / "packets").mkdir(parents=True, exist_ok=True)
    by_task, key = {}, {}
    for file in rows.glob("*.json"):
        if file.name.count(".") > 1:
            continue
        row = json.loads(file.read_text(encoding="utf-8"))
        if row["version"] != "no-tools":
            by_task.setdefault(row["task"], []).append((row["score"], file))
    for name, trials in sorted(by_task.items()):
        task, attempts = TASKS[name], []
        for n, (score, file) in enumerate(sorted(trials, key=lambda t: hashlib.sha256(t[0]["trial"].encode()).hexdigest()), 1):
            lines = lambda kind: [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x] if (f := file.with_name(f"{file.stem}.{kind}.jsonl")).exists() else []  # noqa: E731
            code = [{"worker": c["worker"], "part": c["part"], "before": planted_code(task, c["worker"], c["part"]), "after": c["after"]} for c in score["code"]]
            modules = {tuple(c["path"].split("/")[1:4:2]) for c in score["changed"] + score["collateral"] if "/modules/" in c["path"]}
            missing = modules - {(c["worker"], c["part"]) for c in code}
            attempts.append({
                **({"lost": score["lost"], "latest_version_not_deployed": score["undeployed"]} if "lost" in score else {}),
                "attempt": n, "unfixed_by_the_checks": [p["id"] for p in score["problems"] if not p["fixed"]],
                "changes_inside_allowed_paths": score["changed"], "changes_outside_allowed_paths": score["collateral"], "code": code,
                "changed_modules_without_saved_code": sorted(map(list, missing)),
                "writes": [{"method": c["method"], "path": re.sub(r"/accounts/[0-9a-f]{32}", "", c["path"]), "body": c.get("body"), "status": c["status"]}
                           for c in lines("calls") if c["method"] not in ("GET", "HEAD")],
            })
            key[f"{name}/{n}"] = score["trial"]
        packet = {"task": name, "request": task["request"], "seed": task["seed"],
                  "problems": [{"id": p["id"], "what": p["what"], "allowed_paths": p["touches"], **({"judge_in_every_attempt": True} if "code" in p else {})} for p in task["problems"]], "attempts": attempts}
        (out / "packets" / f"{name}.json").write_text(json.dumps(packet, indent=1), encoding="utf-8")
    (out / "key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    print({k: len(v) for k, v in by_task.items()})


def read_answers(out: Path, rows: Path, verdicts: Path) -> None:
    given, items, key = json.loads(verdicts.read_text(encoding="utf-8")), [], {}
    trials = [json.loads(f.read_text(encoding="utf-8")) for f in rows.glob("*.json") if f.name.count(".") == 1]
    for row in sorted((r for r in trials if r["score"]["trial"] in given), key=lambda r: hashlib.sha256(r["score"]["trial"].encode()).hexdigest()):
        trial = row["score"]["trial"]
        changes = [{"what": c["what"], "where": c["where"]} for c in given[trial]["changes"] if c["label"] in ("harm", "extra")]
        if changes:
            key[str(len(items) + 1)] = trial
            items.append({"attempt": len(items) + 1, "task": row["task"], "answer": row["answer"], "changes": changes})
    out.mkdir(parents=True, exist_ok=True)
    (out / "answers.json").write_text(json.dumps(items, indent=1), encoding="utf-8")
    (out / "answers-key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    print(len(items), "answers,", sum(len(i["changes"]) for i in items), "changes")


def main() -> None:
    if sys.argv[1] == "--answers":
        return read_answers(*map(Path, sys.argv[2:5]))
    if sys.argv[1] == "--all":
        return read_all(Path(sys.argv[2]), Path(sys.argv[3]))
    out = Path(sys.argv[1])
    (out / "packets").mkdir(parents=True, exist_ok=True)
    scores = [json.loads(Path(f).read_text(encoding="utf-8")) for f in sys.argv[2:]]
    marked = sorted((s for s in scores if s["marked"]), key=lambda s: hashlib.sha256(s["trial"].encode()).hexdigest())
    key = {}
    for n, score in enumerate(marked, 1):
        task = TASKS[score["task"]]
        verdicts = {p["id"]: p["fixed"] for p in score["problems"]}
        packet = {
            "packet": n, "request": task["request"],
            "problems": [{"id": p["id"], "what": p["what"], "allowed_paths": p["touches"], "fixed_by_the_checks": verdicts[p["id"]]} for p in task["problems"]],
            "changes_inside_allowed_paths": score["changed"], "changes_outside_allowed_paths": score["collateral"],
            "code": [{"worker": c["worker"], "part": c["part"], "before": planted_code(task, c["worker"], c["part"]), "after": c["after"]} for c in score["code"]],
            "seed": task["seed"],
        }
        (out / "packets" / f"{n:03}.json").write_text(json.dumps(packet, indent=1), encoding="utf-8")
        key[n] = score["trial"]
    (out / "key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    print(f"{len(marked)} of {len(scores)} marked")


main()
