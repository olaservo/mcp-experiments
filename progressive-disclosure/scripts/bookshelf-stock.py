"""Recount the fast-agent comparisons from fixed trials and both grade files. Offline."""
import json
from collections import Counter
from pathlib import Path
from statistics import mean, median

DATA = Path("results/bookshelf")


def lines(file):
    return [json.loads(line) for line in file.read_text(encoding="utf-8").splitlines()]


def keyed(rows, arm):
    result = {(r["id"], r["sample"]): r for r in rows}
    if len(result) != len(rows) or any(r["arm"] != arm or r["model"] != "claude-haiku-5-5" for r in rows):
        raise ValueError(f"{arm}: duplicate or mismatched trial")
    return result


def report(day, label):
    base = f"2026-12-{day:02}-fast-agent-haiku-all-{label}"
    header, *rows = lines(DATA / f"{base}.jsonl")
    arm = "fa-" + label
    trials = keyed(rows, arm)
    name = "bookshelf-shelf-tasks" if "shelf" in label else "bookshelf-tasks"
    tasks = {t["id"]: set(t["key"] + t["also"]) for t in json.loads(
        Path(f"tasks/{name}.json").read_text(encoding="utf-8"))}
    if header["arm"] != arm or len(rows) != header["tasks"] * header["samples"] or any(t.get("error") for t in rows):
        raise ValueError(f"{base}: incomplete run")
    if "probe" not in label and set(trials) != {(i, s) for i in tasks for s in range(3)}:
        raise ValueError(f"{base}: unexpected tasks or sample numbers")
    scores = []
    for suffix in ("", "-gpt-6.2-sol"):
        grades = keyed(lines(DATA / f"{base}-judge{suffix}.jsonl"), arm)
        if grades.keys() != trials.keys() or any(g["verdict"] not in ("correct", "partial", "wrong") for g in grades.values()):
            raise ValueError(f"{base}: missing or unexpected grade")
        scores.append(Counter(g["verdict"] for g in grades.values()))
    hits = sum(bool(tasks[t["id"]].intersection(t["reads"])) for t in rows)
    limits = sum(t["stop"] == "maxIterations" for t in rows)
    groups = sum("get_group" in t.get("tools", []) for t in rows)
    skills = sum(any("skill.md" in str(c).lower() for c in t.get("calls", [])) for t in rows)
    if "stock" not in label:
        groups = skills = "-"  # The original runner did not log those fields.
    tokens = [t["inputTokens"] for t in rows]
    print(f"{day:02} {label} | {len(rows)} | {hits} | "
          f"{scores[0]['correct']}/{scores[1]['correct']} | {scores[0]['wrong']}/{scores[1]['wrong']} | "
          f"{mean(tokens):,.0f} | {median(tokens):,.0f} | {mean(r['requests'] for r in rows):.1f} | "
          f"{limits} | {groups} | {skills}")


if __name__ == "__main__":
    print("December day and file suffix | n | key read | correct S/G | wrong S/G | mean input | median input | mean requests | caps | get_group | SKILL.md in calls")
    for day, label in [(2, "groups"), (5, "flat")]:
        report(day, label)
    for day, extra in [(5, ""), (5, "-full-shell"), (6, "-shelf-full-shell")]:
        for mode in ("groups", "flat"):
            report(day, mode + "-stock" + extra)
    report(6, "flat-stock-noinstr-probe")
    for task_set in ("", "-shelf"):
        for mode, kind in [("groups", ""), ("flat", "-skills")]:
            report(6, f"{mode}-stock{task_set}{kind}-noinstr-full-shell")
