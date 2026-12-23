"""Asks for each task once with no manuals and once with the pages it needs, and scores the programs.

python probe.py <blood source> <out folder>     HF_TOKEN in the environment. One request each, no tools.
"""
import io, json, os, re, subprocess, sys, tarfile, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import scorer

MODEL, EFFORT, MAX_TOKENS = "deepseek-ai/DeepSeek-V4.1-Flash-1017:pearl-research", "low", 32000
here, src, out = Path(__file__).parent, Path(sys.argv[1]), Path(sys.argv[2])
SYSTEM = "You are a programmer. Reply with the complete file in one code block."
sigs = {n: (src / "sigs" / f"{n}.sig").read_text(encoding="utf-8").split("\n") for n in ("pkg", "std")}

def pages(task):
    """The pages in meta.json with the skill and the language guide, and signatures for the packages and std modules the reference uses."""
    meta = json.loads((task / "meta.json").read_text(encoding="utf-8")); code = (task / "reference.blood").read_text(encoding="utf-8")
    names = [p for p in dict.fromkeys(["skills/blood/SKILL.md", "docs/guide/language.md", *meta["pages"]]) if not p.endswith(".sig")]
    parts = [(n, (src / n).read_text(encoding="utf-8")) for n in names]
    modules = set(re.findall(r"\bstd\.([a-z]\w*)", code)) | {"Vec", "Map", "Option", "str"}
    for kind, wanted in (("pkg", meta["packages"]), ("std", sorted(modules))):
        for w in wanted:
            prefix = w if kind == "pkg" else rf"(?:std\.)?{w}"
            lines = [l for l in sigs[kind] if re.match(rf"[\w ]+ {prefix}\b", l)]
            if lines: parts.append((f"signatures of {w}", "\n".join(lines)[:60000]))
    return "\n\n".join(f"<page name=\"{n}\">\n{t}\n</page>" for n, t in parts)

def ask(job):
    task, arm = job
    request = (task / "request.md").read_text(encoding="utf-8")
    user = request if arm == "no-manuals" else f"{pages(task)}\n\n{request}"
    body = json.dumps({"model": MODEL, "reasoning_effort": EFFORT, "max_tokens": MAX_TOKENS, "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]}).encode()
    began, error = time.time(), None
    for wait in (0, 5, 20):
        time.sleep(wait)
        try:
            req = urllib.request.Request("https://router.huggingface.co/v1/chat/completions", body, {"Authorization": "Bearer " + os.environ["HF_TOKEN"], "Content-Type": "application/json"})
            r = json.load(urllib.request.urlopen(req, timeout=300)); break
        except urllib.error.HTTPError as e: error = f"{e.code} {e.read()[:200]!r}"
        except Exception as e: error = repr(e)[:200]
    else: return {"task": task.name, "arm": arm, "error": error}
    text = r["choices"][0]["message"].get("content") or ""
    blocks = re.findall(r"```[^\n]*\n(.*?)```", text, re.S)
    return {"task": task.name, "arm": arm, "stop": r["choices"][0].get("finish_reason"), "usage": r.get("usage"), "seconds": round(time.time() - began, 1), "text": text, "program": max(blocks, key=len) if blocks else text}

tasks = sorted(t for t in (here / "tasks").iterdir() if not t.name.startswith("example"))
with ThreadPoolExecutor(8) as pool: rows = list(pool.map(ask, [(t, a) for t in tasks for a in ("no-manuals", "given")]))
buf = io.BytesIO()
with tarfile.open(fileobj=buf, mode="w") as tar:
    for r in rows:
        if "program" not in r: continue
        for name, data in (("reference.blood", r["program"].encode()), ("tests.blood", (here / "tasks" / r["task"] / "tests.blood").read_bytes())):
            info = tarfile.TarInfo(f"{r['task']}--{r['arm']}/{name}"); info.size = len(data); tar.addfile(info, io.BytesIO(data))
out.mkdir(parents=True, exist_ok=True); (out / "answers.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
p = subprocess.run(scorer.command(), input=buf.getvalue(), capture_output=True, timeout=600)
if p.returncode: sys.exit(p.stderr.decode(errors="replace")[-800:])
scores = {s["task"]: s for s in map(json.loads, p.stdout.decode().splitlines())}
for r in rows:
    s = scores.get(f"{r['task']}--{r['arm']}", {}); r |= {"result": s.get("result", "error"), "packages": s.get("packages"), "output": s.get("output")}
(out / "answers.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
for r in rows: print(f"{r['task']:18} {r['arm']:11} {r['result']:9} {r.get('stop')} in={(r.get('usage') or {}).get('prompt_tokens')} out={(r.get('usage') or {}).get('completion_tokens')} {r.get('seconds')}s {r['packages']} {r.get('error', '')}")
