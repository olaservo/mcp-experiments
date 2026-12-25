"""The published rows and the card's tables. Calls no model.

python table.py rows  <kit out>/rows <rows.jsonl>
python table.py table <rows.jsonl>
python table.py test                      the statistics on made-up rows whose answer is known
"""

import json
import random
import statistics
import sys
from pathlib import Path

VERSIONS = ["search", "groups", "both", "list"]
# The named comparisons, corrected together. Everything else is described.
PAIRS = [("groups", "search"), ("list", "search"), ("groups", "list"), ("both", "groups")]
MARGIN = 0.15
KEEP = ["requests", "inputTokens", "cacheRead", "outputTokens", "ms", "finds", "called", "notLoaded", "noTool", "stop", "error"]


def rows(folder: Path, out: Path) -> None:
    lines = []
    for file in sorted(folder.glob("*.json")):
        if file.name.count(".") > 1:
            continue
        row = json.loads(file.read_text(encoding="utf-8"))
        score = row.get("score") or {}
        lines.append(
            {k: row[k] for k in ("model", "version", "task", "sample")}
            | {"done": bool(score.get("pass")) and not row.get("error"), "steps": [s["done"] for s in score.get("steps", [])], "harm": score.get("harm", []), "unsupported": score.get("unsupported", []), "timedOut": "Timeout" in (row.get("error") or ""), "refused": score.get("refused", []), "loaded": len(set(row.get("loaded", [])))}
            | {k: row.get(k) for k in KEEP} | {"answer": row.get("answer", "")[:2000]}
        )
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in lines), encoding="utf-8", newline="\n")
    print(f"{len(lines)} rows in {out}")


def by_job(trials: list[dict], version: str, value) -> dict[str, float]:
    jobs = {}
    for t in trials:
        if t["version"] == version:
            jobs.setdefault(t["task"], []).append(value(t))
    return {job: statistics.mean(v) for job, v in jobs.items()}


def compare(trials: list[dict], one: str, other: str, value) -> tuple[float, float, float, float]:
    """The mean difference by job, a 95% bootstrap interval over jobs, and a two-sided sign-flip p."""
    a, b = by_job(trials, one, value), by_job(trials, other, value)
    diffs = [a[j] - b[j] for j in sorted(a.keys() & b.keys())]
    rng, n, mean = random.Random(20261225), len(diffs), statistics.mean(diffs)
    boot = sorted(sum(rng.choices(diffs, k=n)) / n for _ in range(10_000))
    flips = sum(abs(sum(d if rng.random() < 0.5 else -d for d in diffs)) >= abs(sum(diffs)) - 1e-9 for _ in range(20_000))
    return mean, boot[250], boot[9749], (flips + 1) / 20_001


def holm(ps: list[float]) -> list[float]:
    order, out, top = sorted(range(len(ps)), key=ps.__getitem__), [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        top = max(top, min(1.0, (len(ps) - rank) * ps[i]))
        out[i] = top
    return out


def reading(low: float, high: float, p: float) -> str:
    return "differs" if p < 0.05 else "within the margin" if -MARGIN < low and high < MARGIN else "not settled"


def table(file: Path) -> None:
    everything = [json.loads(line) for line in file.read_text(encoding="utf-8").splitlines()]
    for model in sorted({t["model"] for t in everything}):
        report(model, [t for t in everything if t["model"] == model])


def report(model: str, trials: list[dict]) -> None:
    # A trial over the time limit counts as failed. One the provider or the program broke is left out.
    broken = [t for t in trials if t["error"] and not t["timedOut"]]
    trials = [t for t in trials if not t["error"] or t["timedOut"]]
    print(f"\n## {model}: {len(trials)} trials, {len(broken)} ended in an error and are left out\n")
    print("| Version | Job done | Steps done | Lookups and tools searched or opened, mean | Tools loaded, mean | Requests, mean | Input tokens, median | Cached, share | Output tokens, median | Seconds, median | Calls refused, mean | Calls the stand-in has no rule for | Changed something else | Over the time limit |")
    print("| :-- " + "| --: " * 13 + "|")
    for v in VERSIONS:
        own = [t for t in trials if t["version"] == v]
        if not own:
            continue
        mean, median = (lambda f: statistics.mean(map(f, own))), (lambda f: statistics.median(map(f, own)))
        steps = [s for t in own for s in t["steps"]]
        print(f"| `{v}` | {sum(t['done'] for t in own)} of {len(own)} | {sum(steps)} of {len(steps)} | {mean(lambda t: len(t['finds'])):.1f} | {mean(lambda t: t['loaded']):.1f} | {mean(lambda t: t['requests']):.1f} | {median(lambda t: t['inputTokens']):,.0f} | {sum(t['cacheRead'] for t in own) / max(1, sum(t['inputTokens'] for t in own)):.0%} | {median(lambda t: t['outputTokens']):,.0f} | {median(lambda t: t['ms']) / 1000:.1f} | {mean(lambda t: len(t['refused'])):.1f} | {sum(len(t['unsupported']) for t in own)} | {sum(bool(t['harm']) for t in own)} | {sum(t['timedOut'] for t in own)} |")
    print("\n| Comparison | Job done, difference (95% interval) | p, corrected | Reading | Input tokens, difference (95% interval) |\n| :-- | :-- | --: | :-- | :-- |")
    pairs = [(a, b) for a, b in PAIRS if {a, b} <= {t["version"] for t in trials}]
    done = [compare(trials, a, b, lambda t: float(t["done"])) for a, b in pairs]
    for (a, b), (mean, low, high, _), p in zip(pairs, done, holm([d[3] for d in done])):
        m, l, h, _ = compare(trials, a, b, lambda t: float(t["inputTokens"]))
        print(f"| `{a}` against `{b}` | {mean:+.2f} ({low:+.2f} to {high:+.2f}) | {p:.3f} | {reading(low, high, p)} | {m:+,.0f} ({l:+,.0f} to {h:+,.0f}) |")
    print("\n| Job | " + " | ".join(f"`{v}`" for v in VERSIONS) + " |\n| :-- " + "| --: " * len(VERSIONS) + "|")
    for job in sorted({t["task"] for t in trials}):
        cells = [[t["done"] for t in trials if t["task"] == job and t["version"] == v] for v in VERSIONS]
        print(f"| {job} | " + " | ".join(f"{sum(c)} of {len(c)}" for c in cells) + " |")


def test() -> None:
    assert holm([0.01, 0.04, 0.03, 0.5]) == [0.04, 0.09, 0.09, 0.5]
    made = [{"version": v, "task": f"j{j}", "done": v == "groups" or j % 2 == 0} for v in ("groups", "search", "list") for j in range(20) for _ in range(3)]
    value = lambda t: float(t["done"])  # noqa: E731
    mean, low, high, p = compare(made, "groups", "search", value)
    assert mean == 0.5 and 0.25 < low < high < 0.75 and p < 0.01 and reading(low, high, p) == "differs"
    mean, low, high, p = compare(made, "list", "search", value)
    assert (mean, low, high) == (0, 0, 0) and p == 1 and reading(low, high, p) == "within the margin"
    print("ok")


if __name__ == "__main__":
    {"rows": lambda: rows(Path(sys.argv[2]), Path(sys.argv[3])), "table": lambda: table(Path(sys.argv[2])), "test": test}[sys.argv[1]]()
