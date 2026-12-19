"""Build data/handbook.json from the NASA Systems Engineering Handbook PDF.

python build_handbook.py <nasa_systems_engineering_handbook_0.pdf>   (needs pypdf)
Source: https://www.nasa.gov/wp-content/uploads/2018/09/nasa_systems_engineering_handbook_0.pdf
One entry per bookmark. Section ids are hashes, so a URI cannot be guessed from a title.
"""

import hashlib
import json
import re
import sys
from pathlib import Path

from pypdf import PdfReader

SHA256 = "8eeb4887a4dc57a23049da7dd2ed556833cf98e214b240468d987873164ff688"
raw = Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(raw).hexdigest() == SHA256, "not the PDF this was built from"
reader = PdfReader(sys.argv[1])
pages = [(p.extract_text() or "") for p in reader.pages]


def clean(page: str) -> str:
    lines = [re.sub(r"\s+", " ", x).strip() for x in page.split("\n")]
    return "\n".join(x for x in lines if x and not re.search(r"^\d+$|NASA SYSTEMS ENGINEERING HANDBOOK$", x))


pages = [clean(p) for p in pages]
marks: list[tuple[int, str, int]] = []


def walk(items: list, depth: int = 0) -> None:
    for item in items:
        if isinstance(item, list):
            walk(item, depth + 1)
        else:
            marks.append((depth, " ".join(re.sub(r"[\x00-\x1f]", " ", item.title).split()), reader.get_destination_page_number(item)))


walk(reader.outline)
starts = []
for _, title, page in marks:
    words = re.sub(r"^[\d.]+\s+|^Appendix \w+:?\s*", "", title).split()[:5]
    found = re.search(r"\s+".join(map(re.escape, words)), pages[page], re.I)
    at = pages[page].rfind("\n", 0, found.start()) + 1 if found else 0
    starts.append((page, at))
sections = []
for n, (depth, title, _) in enumerate(marks):
    (p, a) = starts[n]
    (q, b) = starts[n + 1] if n + 1 < len(marks) else (len(pages) - 1, len(pages[-1]))
    if (q, b) <= (p, a):
        text = pages[p][a:]
    elif p == q:
        text = pages[p][a:b]
    else:
        text = "\n".join([pages[p][a:], *pages[p + 1 : q], pages[q][:b]])
    ident = hashlib.sha256(f"{n} {title}".encode()).hexdigest()[:6]
    body = " ".join(text.split("\n")[1:])
    opening = re.match(r".{40,220}?[.:](?=\s)", body) or re.match(r".{0,180}(?=\s|$)", body)
    sections.append(
        {"id": ident, "title": title, "depth": depth, "page": p + 1, "opening": opening.group(0).strip(), "text": text.strip()}
    )
out = Path(__file__).parent / "data" / "handbook.json"
out.write_text(json.dumps(sections, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
contents = "\n".join(f"{'  ' * s['depth']}- {s['title']} (handbook://section/{s['id']}): {s['opening']}" for s in sections)
print(len(sections), "sections, ids unique:", len({s["id"] for s in sections}) == len(sections), "contents", len(contents), "chars")
sizes = [len(s["text"]) for s in sections]
print("over 4000:", sum(x > 4000 for x in sizes), "over 16000:", sum(x > 16000 for x in sizes), "under 200:", [s["title"] for s in sections if len(s["text"]) < 200])
