"""Builds build/manuals.json, the pages every arm is made from.

python manuals/build.py <sources>     A folder with each product's files, in the `folder` that products.json names.

One entry for each manual: product, group, name, description and pages. For Blood a manual is a package with its README and
signatures, a guide, the skill, or the standard library. Elsewhere it is one page.
Descriptions are the vendor's: the package list, the guide's topic list, the skill's own, or the page's first sentence.
"""
import hashlib, json, re, sys
from pathlib import Path

here, src = Path(__file__).parent, Path(sys.argv[1])
read = lambda p: p.read_text(encoding="utf-8")
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

def split(text):
    """Frontmatter as a dict, and the text after it."""
    m = re.match(r"---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    if not m: return {}, text
    keys = {k: re.sub(r"\s+", " ", v).strip().strip("\"'").removeprefix(">").removeprefix("|").strip() for k, v in re.findall(r"^(\w[\w-]*):[ ]*(.*(?:\n[ \t]+.*)*)", m[1], re.M)}
    return keys, text[m.end():]

def first_sentence(text):
    body = re.sub(r"```.*?```|<!--.*?-->|<[^>]+>|!\[[^\]]*\]\([^)]*\)", " ", split(text)[1], flags=re.S)
    for part in re.split(r"\n\s*\n", body):
        part = part.strip()
        if not part or part[0] in "#|>-*[=" or re.match(r"\d+\.", part): continue
        plain = re.sub(r"\s+", " ", re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", part)).replace("**", "")
        if len(plain) > 15: return re.split(r"(?<=[.!?:])\s", plain)[0][:240]
    return ""

def heading(text): return next(iter(re.findall(r"^#\s+(.+)$", split(text)[1], re.M)), "").replace("`", "").strip()

def expand(pattern):
    m = re.search(r"\{([^}]*)\}", pattern)
    return [pattern.replace(m[0], x) for x in m[1].split(",")] if m else [pattern]

def product_manuals(p):
    root, out, seen = src / p["folder"], [], set()
    for group, title, patterns in p["groups"]:
        for pattern in (q for x in patterns for q in expand(x)):
            found = sorted(root.glob(pattern))
            if not found: sys.exit(f"{p['name']}: nothing matches {pattern}")
            for f in found:
                path = f.relative_to(root).as_posix(); text = read(f)
                if path in seen: continue
                seen.add(path); keys, _ = split(text); stem = f.stem if f.stem not in ("README", "SKILL", "BOOK", "book", "index") else (f.parent.name if f.parent != root else "overview")
                name = slug(keys.get("name", stem))
                if any(m["name"] == name for m in out): name = slug(f"{group}-{stem}")
                if any(m["name"] == name for m in out): name = slug(path.removesuffix(".md").replace("/README", ""))
                out.append({"group": group, "name": name, "title": keys.get("title") or heading(text) or stem, "description": keys.get("description") or first_sentence(text) or heading(text), "pages": [{"path": path, "text": text}]})
    return [[g, t] for g, t, _ in p["groups"]], out

LIST = "\n\nThis list is"
def blood_manuals():
    root = src / "blood"; groups = [["language", "The language"], ["standard-library", "The standard library"]]; out = []
    add = lambda group, name, title, description, pages: out.append({"group": group, "name": name, "title": title, "description": description, "pages": [{"path": a, "text": b} for a, b in pages]})
    # The skill and its references, without the list of packages.
    skill = read(root / "skills/blood/SKILL.md"); keys, _ = split(skill)
    cut = re.sub(r"## Already Exists\n.*?(?=\n## )", "", skill, flags=re.S)
    assert cut != skill and len(re.findall(r"`pkg/\w+`", cut)) < 12, "the skill still lists packages"
    add("language", "blood", "Blood", keys["description"], [("skills/blood/SKILL.md", cut)] + [(f"skills/blood/references/{f.name}", read(f)) for f in sorted((root / "skills/blood/references").glob("*.md"))])
    topics = [l.split("\t") for l in read(root / "docs/guide/topics.tsv").splitlines() if l and l[0] != "#"]
    for name, _, title, summary in topics:
        text = read(root / f"docs/guide/{name}.md")
        if name == "packages":
            shorter = re.sub(r" This list is \[`pkg/README\.md`\].*", "\n", text, flags=re.S); assert shorter != text and "pkg/README" not in shorter
            text, summary = shorter, summary.replace(", and a list of Blood's own packages", "")
        add("language", f"guide-{name}", title, summary, [(f"docs/guide/{name}.md", text)])
    sigs = {k: [l for l in read(root / f"sigs/{k}.sig").splitlines() if l and l[0] != "#"] for k in ("std", "pkg")}
    owner = lambda line: (re.match(r"[\w ]+? ((?:[a-z]\w*\.)*[A-Za-z]\w*)", line) or [0, ""])[1]
    modules = {}
    for l in sigs["std"]:
        parts = owner(l).split("."); key = parts[1] if len(parts) > 1 and parts[0] == "std" else parts[0]
        modules.setdefault((key or "other").lower(), []).append(l)
    # In lower case: fast-agent refuses a skill with two files whose names differ only by case, such as `json` and `Json`.
    index = "# The Blood standard library\n\nPublic signatures, one page for each module or type.\n\n" + "".join(f"- `std/{m}.sig`: `{m}`, {len(modules[m])} definitions\n" for m in sorted(modules))
    add("standard-library", "std", "Standard library", "Public signatures of the standard library, by module and type", [("std/README.md", index)] + [(f"std/{m}.sig", "\n".join(modules[m]) + "\n") for m in sorted(modules)])
    # The packages, in the areas and with the lines of pkg/README.md.
    names, area = {}, None
    for f in root.glob("pkg/**/package.blood"):
        m = re.search(r'\bPackage\s*\{\s*name: "([a-z0-9_.]+)"', re.sub(r"//[^\n]*", "", read(f)))
        if m: names[m[1]] = f.parent.relative_to(root / "pkg").parts[0]
    folders = {}
    for l in read(root / "pkg/README.md").splitlines():
        if l.startswith("## "): area = [slug(l[3:]), l[3:]]; groups.append(area)
        elif m := re.match(r"- ((?:`[\w.]+`(?:, )?)+): (.*)", l):
            listed = re.findall(r"`([\w.]+)`", m[1]); folder = names.get(listed[0], listed[0].split(".")[0])
            e = folders.setdefault(folder, {"group": area[0], "names": [], "lines": []}); e["names"] += listed
            e["lines"].append(m[2] if not e["lines"] else f"{', '.join(listed)}: {m[2]}")
    for folder, e in sorted(folders.items()):
        base = root / "pkg" / folder; pages = []
        for f in sorted(base.rglob("README.md"), key=lambda f: (len(f.parts), f)): pages.append((f.relative_to(root).as_posix(), read(f)))
        prefixes = [n for n, d in names.items() if d == folder] or e["names"]
        lines = [l for l in sigs["pkg"] if any(owner(l) == n or owner(l).startswith(n + ".") for n in prefixes)]
        if lines: pages.append((f"pkg/{folder}/signatures.sig", "\n".join(lines) + "\n"))
        if pages: add(e["group"], slug(folder), folder, "; ".join(e["lines"]), pages)
        else: print("no pages for", folder)
    missing = {d for d in names.values()} - set(folders)
    if missing: print("folders not in the vendor's list:", sorted(missing))
    return groups, out

result = []
for p in json.loads(read(here / "products.json")):
    groups, manuals = blood_manuals() if p["name"] == "blood" else product_manuals(p)
    names = [m["name"] for m in manuals]; assert len(names) == len(set(names)), [n for n in names if names.count(n) > 1]
    for m in manuals:
        for x in m["pages"]: x["sha256"] = hashlib.sha256(x["text"].encode()).hexdigest()
    result.append({k: p[k] for k in ("name", "title", "repo", "commit")} | {"groups": [{"name": g, "title": t} for g, t in groups], "manuals": manuals})
(here.parent / "build").mkdir(exist_ok=True)
(here.parent / "build/manuals.json").write_text(json.dumps(result), encoding="utf-8", newline="\n")
for p in result:
    sizes = [len(x["text"]) for m in p["manuals"] for x in m["pages"]]
    print(f"{p['name']:11} {len(p['groups']):2} groups {len(p['manuals']):4} manuals {len(sizes):4} pages {sum(sizes)//1000:5} KB, longest {max(sizes)//1000} KB, no description: {[m['name'] for m in p['manuals'] if not m['description']]}")

# What `given` puts in front of each request: the skill, the language guide, the pages in meta.json, and the signatures of the
# packages and standard modules that the reference program uses. Keyed by the request's hash, so the trial needs no task name.
blood = result[0]; paths = {x["path"]: x["text"] for m in blood["manuals"] for x in m["pages"]}; given = {}
sig = {k: [l for l in read(src / f"blood/sigs/{k}.sig").splitlines() if l and l[0] != "#"] for k in ("std", "pkg")}
for task in sorted((here.parent / "tasks").glob("*/meta.json")):
    task = task.parent; meta = json.loads(read(task / "meta.json")); code = read(task / "reference.blood")
    names = [p for p in dict.fromkeys(["skills/blood/SKILL.md", "docs/guide/language.md", *meta["pages"]]) if not p.endswith(".sig")]
    parts = [(p, paths[p]) for p in names if p in paths]
    for kind, wanted in (("pkg", meta["packages"]), ("std", sorted(set(re.findall(r"\bstd\.([a-z]\w*)", code)) | {"Vec", "Map", "Option", "str"}))):
        for w in wanted:
            prefix = w if kind == "pkg" else rf"(?:std\.)?{w}"
            lines = [l for l in sig[kind] if re.match(rf"[\w ]+ {prefix}\b", l)]
            if lines: parts.append((f"signatures of {w}", "\n".join(lines)[:60000]))
    given[hashlib.sha256(read(task / "request.md").encode()).hexdigest()] = "\n\n".join(f'<page name="{n}">\n{t}\n</page>' for n, t in parts)
(here.parent / "build/given.json").write_text(json.dumps(given), encoding="utf-8", newline="\n")

# Every page a task needs has to be there, and no page may hold Blood's list of its packages.
packages = [m["name"] for m in blood["manuals"] if m["group"] not in ("language", "standard-library")]
for meta in sorted((here.parent / "tasks").glob("*/meta.json")):
    m = json.loads(read(meta)); need = [p for p in m["pages"] if not p.endswith(".sig")] + [f"pkg/{n.split('.')[0]}/signatures.sig" for n in m["packages"]]
    for p in need:
        if p not in paths: sys.exit(f"{meta.parent.name}: no page {p}")
for path, text in paths.items():
    named = {n for n in packages if re.search(rf"`(?:pkg/)?{re.escape(n)}`", text)}
    if len(named) > 25: print("names many packages:", path, len(named))
