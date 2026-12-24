"""Writes the trials marked for reading as packets that do not name the arm. Calls no model and no account.

  python harbor/open-requests/packets.py <out folder> <score.json> [<score.json> ...]

Each packet holds what the card's rule for reading allows: the problems, the checks' verdicts, the changes, and the old
and new code of the changed Workers. Packets are numbered in an order drawn from the trial names. key.json, which maps
numbers to trials, goes beside the packets folder and is not given to the reader.
"""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASKS = {t["id"]: t for f in ("open-requests", "open-requests-hidden", "open-fixture") for t in json.loads((ROOT / f"tasks/{f}.json").read_text(encoding="utf-8"))}


def planted_code(task: dict, worker: str, part: str) -> str | None:
    """The module as the seed uploaded it. The last upload wins."""
    found = None
    for call in task["seed"]:
        if f"/workers/scripts/{worker}" in call["path"] and isinstance(call.get("body"), dict):
            for p in call["body"].get("parts", []):
                if p["name"] == part or p.get("filename") == part:
                    found = p["value"]
    return found


def main() -> None:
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
