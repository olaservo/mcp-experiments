"""Confirm that the facts in every tasks/*/meta.json are where they say they are.

Usage: python facts_check.py [path of the Blood source]

For each fact, the pattern has to match the page, starting at the line named, and has to match every file in
`elsewhere`. A match in any other file of the source is a problem too, because the list is then incomplete or
the pattern too loose. Names under `pages` and `packages` have to exist.
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KINDS = {"package", "signature", "language", "behaviour"}
KEYS = {"id", "what", "kind", "page", "line", "elsewhere", "pattern"}


def is_page(name):
    return bool(re.fullmatch(r"docs/guide/[\w-]+\.md|skills/blood/SKILL\.md|skills/blood/references/[\w-]+\.md|pkg/\w+/README\.md|sigs/(std|pkg)\.sig", name))


def lines_matched(pattern, text):
    return {text.count("\n", 0, m.start()) + 1 for m in pattern.finditer(text)}


def check_fact(fact, pages, files):
    if set(fact) != KEYS:
        return [f"keys are {sorted(fact)}"]
    problems = []
    if fact["kind"] not in KINDS:
        problems.append(f"unknown kind {fact['kind']}")
    if fact["page"] not in pages:
        problems.append(f"{fact['page']} is not in pages")
    pattern = re.compile(fact["pattern"])
    found = {name: hits for name, text in files.items() if (hits := lines_matched(pattern, text))}
    if fact["line"] not in found.get(fact["page"], ()):
        problems.append(f"no match at {fact['page']}:{fact['line']}")
    listed = {fact["page"], *fact["elsewhere"]}
    problems += [f"no match in {name}" for name in fact["elsewhere"] if name not in found]
    problems += [f"also matches {name}" for name in sorted(set(found) - listed)]
    return problems


def main():
    root = Path(sys.argv[1])
    files = {
        path.relative_to(root).as_posix(): path.read_text(encoding="utf-8", errors="replace")
        for path in root.rglob("*")
        if path.suffix in {".md", ".blood", ".sig"} and ".git" not in path.parts
    }
    tasks = facts = bad = 0
    for meta_path in sorted((HERE / "tasks").glob("*/meta.json")):
        task = meta_path.parent.name
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if meta["kind"] != "larger":
            print(f"--  {task}: skipped, kind is {meta['kind']}")
            continue
        tasks += 1
        problems = [f"{p} is not a page" for p in meta["pages"] if not is_page(p) or p not in files]
        problems += [f"no package {p}" for p in meta["packages"] if f"pkg/{p}/package.blood" not in files]
        if not 5 <= len(meta["facts"]) <= 10:
            problems.append(f"{len(meta['facts'])} facts")
        ids = [fact.get("id") for fact in meta["facts"]]
        if len(set(ids)) != len(ids):
            problems.append("an id is there twice")
        for fact in meta["facts"]:
            facts += 1
            problems += [f"{fact.get('id')}: {p}" for p in check_fact(fact, meta["pages"], files)]
        print(f"{'BAD' if problems else 'ok '} {task}: {len(meta['facts'])} facts")
        for problem in problems:
            print(f"    {problem}")
        bad += len(problems)
    print(f"{tasks} tasks, {facts} facts, {bad} problems")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
