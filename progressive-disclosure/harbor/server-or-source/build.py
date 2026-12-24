"""Makes build/manuals.json and build/docs from Written in Blood's pages, with Blood's own list of its packages put back.

python build.py <Blood's repository at v0.0.20>     after written-in-blood/manuals/build.py and bundle.mjs
"""
import json, shutil, sys
from pathlib import Path

here, repo = Path(__file__).resolve().parent, Path(sys.argv[1])
source = here.parent / "written-in-blood/build"
blood = next(p for p in json.loads((source / "manuals.json").read_text(encoding="utf-8")) if p["name"] == "blood")
back, docs = 0, here / "build/docs"
shutil.rmtree(docs, ignore_errors=True)
for manual in blood["manuals"]:
    for page in manual["pages"]:
        # The pages under std/ are made from the signature file, and share names with other files of the repository.
        if not page["path"].startswith("std/") and (original := repo / page["path"]).exists():
            text = original.read_text(encoding="utf-8")
            back += text != page["text"]
            page["text"] = text
        (docs / page["path"]).parent.mkdir(parents=True, exist_ok=True)
        (docs / page["path"]).write_text(page["text"], encoding="utf-8", newline="\n")
        page.pop("sha256", None)
assert back == 2, f"{back} pages differ from the repository, expected the skill and the guide to packages"
(here / "build/manuals.json").write_text(json.dumps([blood]), encoding="utf-8", newline="\n")
shutil.copy(source / "server.mjs", here / "build/server.mjs")
print(sum(len(m["pages"]) for m in blood["manuals"]), "pages")
