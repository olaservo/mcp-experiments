"""Asks for each task with no manuals and with the pages it needs, then sends back the compiler's errors. No tools.

python probe.py <blood source> <out folder> <model>...     HF_TOKEN in the environment.
<out folder>/<model>.json is written after every round, and a run continues from it.
"""
import io, json, os, re, subprocess, sys, tarfile, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import scorer

MAX_TOKENS, ROUNDS = 32000, 3
BOTH = ("no-manuals", "given")
# Dollars per million input and output tokens, the spend at which no more requests are sent, the effort and the conditions.
MODELS = {
    "deepseek": ("deepseek-ai/DeepSeek-V4.1-Flash-1017:pearl-research", 0.05, 0.30, 0.7, "low", BOTH),
    "glm": ("zai-org/GLM-5.4:primeintellect", 1.2, 4.0, 5.0, "low", BOTH),
    "glm-high": ("zai-org/GLM-5.4:primeintellect", 1.2, 4.0, 5.0, "high", BOTH),
    "qwen": ("Qwen/Qwen4-35B-A3B:primeintellect", 0.06, 0.36, 0.7, "low", BOTH),
}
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

def score(items, hidden):
    """Runs the programs with the hidden tests, or only checks that they compile."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        for r in items:
            files = {"reference.blood": r["program"].encode()}
            if hidden: files["tests.blood"] = (here / "tasks" / r["task"] / "tests.blood").read_bytes()
            for name, data in files.items():
                info = tarfile.TarInfo(f"{r['task']}--{r['arm']}/{name}"); info.size = len(data); tar.addfile(info, io.BytesIO(data))
    with scoring:
        p = subprocess.run(scorer.command(), input=buf.getvalue(), capture_output=True, timeout=900)
    if p.returncode: raise RuntimeError(p.stderr.decode(errors="replace")[-800:])
    return {s["task"]: s for s in map(json.loads, p.stdout.decode().splitlines())}

def send(model, r):
    """One request. Adds the answer to the row, or an error."""
    name, _, _, stop, effort, _ = MODELS[model]
    if spent(model) >= stop: r["error"] = "spend stop"; return
    body = json.dumps({"model": name, "reasoning_effort": effort, "max_tokens": MAX_TOKENS, "messages": r["messages"]}).encode()
    for wait in (0, 5, 20):
        time.sleep(wait)
        try:
            req = urllib.request.Request("https://router.huggingface.co/v1/chat/completions", body, {"Authorization": "Bearer " + os.environ["HF_TOKEN"], "Content-Type": "application/json"})
            began = time.time(); a = json.load(urllib.request.urlopen(req, timeout=600)); break
        except urllib.error.HTTPError as e: r["error"] = f"{e.code} {e.read()[:200]!r}"
        except Exception as e: r["error"] = repr(e)[:200]
    else: return
    r.pop("error", None)
    text = a["choices"][0]["message"].get("content") or ""; blocks = re.findall(r"```[^\n]*\n(.*?)```", text, re.S)
    r["program"] = max(blocks, key=len) if blocks else text
    r["messages"].append({"role": "assistant", "content": text})
    r["rounds"].append({"stop": a["choices"][0].get("finish_reason"), "usage": a.get("usage"), "seconds": round(time.time() - began, 1), "program": r["program"]})

rows, scoring = {}, threading.Lock()
def spent(model):
    _, i, o, *_ = MODELS[model]
    return sum(x["usage"]["prompt_tokens"] * i + x["usage"]["completion_tokens"] * o for r in rows[model] for x in r["rounds"] if x.get("usage")) / 1e6

def probe(model):
    path = out / f"{model}.json"
    rows[model] = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    have = {(r["task"], r["arm"]) for r in rows[model]}
    for t in sorted(t for t in (here / "tasks").iterdir() if not t.name.startswith("example")):
        for arm in MODELS[model][5]:
            if (t.name, arm) in have: continue
            request = (t / "request.md").read_text(encoding="utf-8")
            user = request if arm == "no-manuals" else f"{pages(t)}\n\n{request}"
            rows[model].append({"task": t.name, "arm": arm, "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}], "rounds": []})
    for n in range(ROUNDS + 1):
        todo = [r for r in rows[model] if len(r["rounds"]) == n and not r.get("done")]
        with ThreadPoolExecutor(8) as pool: list(pool.map(lambda r: send(model, r), todo))
        got = [r for r in rows[model] if len(r["rounds"]) == n + 1 and "result" not in r["rounds"][n]]
        full, alone = score(got, True), score(got, False)
        for r in got:
            key = f"{r['task']}--{r['arm']}"; x = r["rounds"][n]
            x |= {"result": full[key]["result"] if r["program"].strip() else "unanswered", "packages": full[key]["packages"], "output": full[key]["output"]}
            # Errors go back only when the program itself does not compile. Nothing is said about the hidden tests.
            if alone[key]["result"] == "refused" and r["program"].strip():
                r["messages"].append({"role": "user", "content": f"The compiler refuses it:\n\n```\n{alone[key]['output'].strip()}\n```\n\nReply with the complete corrected file."})
            else: r["done"] = True
        path.write_text(json.dumps(rows[model], indent=1), encoding="utf-8")
        count = {a: sum(r["rounds"][-1].get("result") == "pass" for r in rows[model] if r["arm"] == a and r["rounds"]) for a in MODELS[model][5]}
        print(f"{model} after round {n}: {count}, ${spent(model):.2f}, errors {[r['error'] for r in rows[model] if r.get('error')][:2]}", flush=True)

out.mkdir(parents=True, exist_ok=True)
with ThreadPoolExecutor(3) as pool: list(pool.map(probe, sys.argv[3:]))
