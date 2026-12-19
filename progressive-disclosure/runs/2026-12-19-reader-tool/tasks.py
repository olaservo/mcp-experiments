"""The six tasks and their keys, computed from data/. `python tasks.py` prints them."""

import json
import re
from pathlib import Path

data = Path(__file__).parent / "data"
sections = json.loads((data / "handbook.json").read_text(encoding="utf-8"))
uri = {s["title"]: f"handbook://section/{s['id']}" for s in sections}
WHERE = "(server workspace)"
CONTENTS = f"The handbook's contents list is the resource handbook://contents {WHERE}."


def title(start: str) -> str:
    (found,) = [t for t in uri if t.startswith(start)]
    return found


last3 = [uri[s["title"]] for s in sections[-3:]]
middle, first_page = title("5.0 "), title("2.4 ")
two = (uri[title("2.1 ")], uri[title("Appendix S")])
deployments = (data / "deployments.txt").read_text(encoding="utf-8").splitlines()
target = deployments[len(deployments) // 2].split()

# Each task: the question, the strings a right answer holds, and the strings that show the model saw what it needed.
TASKS = {
    "t1": (f"{CONTENTS} Give the URIs of the last three sections in that list, and nothing else.", last3, last3),
    "t2": (f"{CONTENTS} What is the URI of the section titled '{middle}'? Reply with the URI only.", [uri[middle]], [uri[middle]]),
    "t3": (f"{CONTENTS} What is the URI of the section titled '{first_page}'? Reply with the URI only.", [uri[first_page]], [uri[first_page]]),
    "t4": (
        f"Two handbook sections are the resources {two[0]} and {two[1]} {WHERE}. The first ends with a table that lines "
        "up NASA's processes with an outside quality standard. Which standard? The second has a numbered part that says to pay "
        "special attention to closeout issues. Which part number? Reply with the standard and the part number.",
        ["AS9100", "8.0"],
        ["AS9100 is a widely", "Pay special attention to closeout issues"],
    ),
    "t5": (
        "The checkout service had a database failover on 2026-12-12, sometime in the early afternoon. Which replica was "
        "promoted? Reply with its name only.",
        ["db-rowan-5"],
        ["db-rowan-5"],
    ),
    "t6": (
        f"Who deployed version {target[3]} of the {target[2]} service? Reply with the name only.",
        [target[-1]],
        [" ".join(target)],
    ),
}
WRONG = {"t5": ["db-larch-2", "db-alder-1"], "t2": [], "t3": []}


def squash(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def correct(task: str, answer: str) -> bool:
    _, key, _ = TASKS[task]
    if task == "t4":
        return "AS9100" in answer and re.search(r"\b8(\.0)?\b", answer.replace("AS9100", "")) is not None
    if task in ("t1", "t2", "t3"):
        return sorted(set(re.findall(r"handbook://section/[0-9a-f]{6}", answer))) == sorted(key)
    return all(k in answer for k in key) and not any(w in answer for w in WRONG.get(task, []))


if __name__ == "__main__":
    for name, (question, key, _) in TASKS.items():
        print(f"{name}: {question}\n    key: {key}")
