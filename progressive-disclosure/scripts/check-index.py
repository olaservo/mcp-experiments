"""Verify every progressive-disclosure card has an index entry, links and a matching status."""
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

root = Path(__file__).resolve().parents[1]
docs = root / "docs"
index = (docs / "results.md").read_text(encoding="utf-8")
cards = {p.name: p for p in (docs / "experiments").glob("*.md")}
catalog = {Path(c["path"]).name: c for c in json.loads(
    (root.parent / "cards.json").read_text(encoding="utf-8"))["experiments"] if c["project"] == root.name}
sections = {title: body for title, body in re.findall(r"^## ([^\n]+)\n(.*?)(?=^## |\Z)", index, re.M | re.S)}
problems = []
if catalog.keys() != cards.keys():
    problems.append("Rebuild cards.json. Different file sets: " + str(catalog.keys() ^ cards.keys()))
for name, path in cards.items():
    data = path.read_text(encoding="utf-8")
    status = re.search(r"^status: (\S+)", data, re.M)[1]
    if catalog.get(name, {}).get("status") != status:
        problems.append(f"{name}: stale catalog status")
    correct = {"planned": "Planned", "abandoned": "Stopped and superseded work",
               "superseded": "Stopped and superseded work", "running": "Running"}.get(status, "What was tested and how")
    for section in ("What was tested and how", "Planned", "Running", "Stopped and superseded work"):
        # Only the first card on a line is the subject. A superseded plan links its successor.
        subjects = re.findall(r"^[^\n]*?\]\(experiments/([^#)]+)", sections.get(section, ""), re.M)
        if (name in subjects) != (section == correct):
            problems.append(f"{name}: check section {section} (status {status})")
    if status in {"reviewed", "not-reviewed"}:
        c = catalog.get(name, {})
        if not c.get("raw_data") or not c.get("results") or not c.get("check", {}).get("commands"):
            problems.append(f"{name}: missing data link, results or check command")
for path in (root / "README.md", docs / "results.md", docs / "results-files.md", docs / "data-and-traces.md", *cards.values()):
    content = path.read_text(encoding="utf-8")
    for url in re.findall(r"\]\(([^)\s]+)\)", content):
        link = urlsplit(url)
        if link.scheme or link.netloc:
            continue
        target = (path.parent / unquote(link.path)).resolve() if link.path else path
        if not target.is_relative_to(root.parent) or not target.exists():
            problems.append(f"{path.name}: missing target for {url}")
        elif link.fragment and target.suffix == ".md":
            text = target.read_text(encoding="utf-8")
            headings = re.findall(r"^#+ (.+)$", text, re.M)
            anchors = {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings}
            if unquote(link.fragment) not in anchors:
                problems.append(f"{path.name}: missing section for {url}")
if problems:
    raise SystemExit("\n".join(problems))
print("All progressive disclosure cards, statuses, data references and local links agree.")
