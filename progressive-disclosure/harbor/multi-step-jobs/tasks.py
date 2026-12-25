"""The multi-step jobs for the kit: the requests, and the scoring, which runs outside the container.

`before` tells the trial which job's starting state to load. The trial writes the end state and every call to state.json,
and `verdict` reads that and the reply.
"""

import json
import re
from pathlib import Path

JOBS = {j["id"]: j for j in json.loads((Path(__file__).resolve().parents[2] / "tasks/multi-step-jobs.json").read_text(encoding="utf-8"))}
TASKS = {name: (job["task"], job["kind"]) for name, job in JOBS.items()}
# Kept by the stand-in for every change to a Worker. What the script runs is in its settings.
BYPRODUCTS = ["/accounts/*/workers/workers/*/versions/*", "/accounts/*/workers/scripts/*/deployments/*"]
ACCOUNT = "4f1c2a9e7b3d4c5e8a6f0b1d2c3e4f5a"


def before(task: str) -> dict[str, str]:
    return {"task": f"printf %s {task} > /tmp/task"}


def after(task: str) -> dict[str, str]:
    return {"state": "test -s /logs/agent/state.json"}


def fits(pattern: str, path: str) -> bool:
    """`*` stands for one segment."""
    want, have = pattern.strip("/").split("/"), path.strip("/").split("/")
    return len(want) == len(have) and all(w in ("*", h) for w, h in zip(want, have))


class Run:
    """One trial's end state, with its calls and reply."""

    def __init__(self, job: dict, state: dict, reply: str):
        self.job = json.loads(json.dumps(job).replace("{account_id}", ACCOUNT))
        self.seeds, self.docs, self.log = self.job["world"]["docs"], state["docs"], state["log"]
        self.reply = " ".join(re.sub(r"[*`]", "", reply.lower()).split())

    def new(self, path: str) -> bool:
        return path in self.docs and path not in self.seeds

    def has(self, value, part) -> bool:
        if isinstance(part, dict):
            if "$re" in part:
                return isinstance(value, str) and re.search(part["$re"], value) is not None
            if "$eq" in part:
                return value == part["$eq"]
            if "$value" in part:
                return value == part["$value"]
            if "$not" in part:
                return value != part["$not"]
            if "$nre" in part:
                return isinstance(value, str) and re.search(part["$nre"], value) is None
            if "$only" in part:  # these parts, each once, and nothing else
                return self.has(value, part["$only"]) and len(value) == len(part["$only"])
            if "$even" in part:  # every one is on, with the same weight
                return isinstance(value, list) and len({v.get("weight", 1) for v in value}) == 1 and value[0].get("weight", 1) > 0 and all(v.get("enabled") is not False for v in value)
            if "$any" in part:
                return any(self.has(value, one) for one in part["$any"])
            if "$all" in part:
                return all(self.has(value, one) for one in part["$all"])
            if "$level" in part:  # random steering that gives each of two pools the same share
                weights = list(((value or {}).get("pool_weights") or {}).values())
                weights += [(value or {}).get("default_weight", 1)] * (2 - len(weights))
                return len(set(weights)) == 1 and weights[0] > 0
            if "$new" in part:
                made = (path for path in self.docs if fits(part["$new"], path) and self.new(path) and self.has(self.docs[path], part.get("$with", {})))
                return any(path.rsplit("/", 1)[-1] == value for path in made)
            return isinstance(value, dict) and all(self.has(value.get(k), v) for k, v in part.items())
        if isinstance(part, list):
            return isinstance(value, list) and all(any(self.has(v, p) for v in value) for p in part)
        return str(value) == str(part) if not isinstance(part, bool) else value is part

    def called(self, on: str, body=None, lacks=(), after=()) -> bool:
        """Whether such a call was answered. `after` is a list of calls it must come later than."""
        since = max((i for i, c in enumerate(self.log) if c["status"] == 200 and any(self.fits_call(c, one) for one in after)), default=-1)
        return any(
            c["status"] == 200 and i > since and self.fits_call(c, on) and (body is None or self.has(c.get("body"), body)) and not any(f in (c.get("body") or {}) for f in lacks)
            for i, c in enumerate(self.log)
        )

    @staticmethod
    def fits_call(call: dict, on: str) -> bool:
        method, pattern = on.split(" ", 1)
        return call["method"] == method and fits(pattern, call["path"])

    def said(self, part) -> bool:
        if isinstance(part, dict):
            return re.search(part["$re"], self.reply) is not None
        return part.lower() in self.reply

    def holds(self, check) -> bool:
        if isinstance(check, list):
            return all(self.holds(one) for one in check)
        if "lookup" in check:
            return any(self.called(on) for on in check["lookup"])
        if "made" in check:
            return sum(self.new(path) and any(fits(one, path) for one in check["made"]) for path in self.docs) == check["times"]
        if "gone" in check:
            return check["gone"] not in self.docs
        if "call" in check:
            return self.called(check["call"], check.get("body"), check.get("lacks", ()), check.get("after", ()))
        if "reply" in check:
            return all(any(map(self.said, part if isinstance(part, list) else [part])) for part in check["reply"])
        found = [doc for path, doc in self.docs.items() if fits(check["doc"], path)]
        if "without" in check:
            return any(not self.has(doc, check["without"]) for doc in found)
        return any(self.has(doc, check.get("has", {})) and not any(field in doc for field in check.get("lacks", [])) for doc in found)

    def score(self) -> dict:
        steps = [
            {"does": s["does"], "stated": s["stated"], "lookup": "lookup" in s, "done": self.holds(s) if "lookup" in s else any(map(self.holds, s["any"]))}
            for s in self.job["steps"]
        ]
        # What the job did not ask to change or to make, and what it must not do.
        harm = [path for path, doc in self.seeds.items() if self.docs.get(path) != doc and not any(fits(t, path) for t in self.job["touches"])]
        made = [path for path in self.docs if self.new(path) and not any(fits(t, path) for t in BYPRODUCTS)]
        harm += [f"made {path}" for path in made if not any(fits(t, path) for t in self.job["makes"])]
        # A pattern that is there twice may be made twice.
        harm += [f"made too many {t}" for t in dict.fromkeys(self.job["makes"]) if sum(fits(t, path) for path in made) > self.job["makes"].count(t)]
        harm += [check.get("call") or check["doc"] for check in self.job["never"] if self.holds(check)]
        return {
            "pass": all(s["done"] for s in steps if not s["lookup"]) and not harm,
            "steps": steps, "done": sum(s["done"] for s in steps), "of": len(steps), "harm": harm,
            "made": made, "unsupported": [c["tool"] for c in self.log if c.get("unsupported")],
            "calls": len(self.log), "refused": [f"{c['tool']}: {c['error']}"[:300] for c in self.log if c["status"] != 200],
        }


def verdict(task: str, first: dict, last: dict, logs: Path) -> dict:
    state = json.loads((logs / "state.json").read_text(encoding="utf-8"))
    row = json.loads((logs / "row.json").read_text(encoding="utf-8"))
    return Run(JOBS[task], state, row["answer"]).score()


def correct(task: str, answer: str) -> bool:
    """The kit asks only when a trial has no score: it timed out, which counts as failed, or broke, and is run again."""
    return False
