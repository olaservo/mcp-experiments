"""Reads a tar of programs on stdin and prints one JSON line for each. Runs inside the scorer container, and in a trial's
container to get the compiler's errors, where there are no hidden tests."""
import io, json, os, re, shutil, subprocess, sys, tarfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PKG = Path("/src/pkg")
ENV = {**os.environ, "PATH": "/opt/blood:" + os.environ["PATH"]}
BASE = Path(os.environ.get("RUNNER_DIR", "/tmp"))
work = BASE / "in"; work.mkdir()
tarfile.open(fileobj=io.BytesIO(sys.stdin.buffer.read())).extractall(work, filter="data")

DIRS = {}
for f in PKG.rglob("package.blood"):
    m = re.search(r'\bPackage\s*\{\s*name: "([a-z0-9_.]+)"', re.sub(r"//[^\n]*", "", f.read_text()))
    if m: DIRS[m[1]] = f.parent

def deps(name):
    return [d for d in re.findall(r'Dep \{\s*name: "([a-z0-9_.]+)"', (DIRS[name] / "package.blood").read_text()) if d in DIRS]

TOKEN = r'''r(#+)".*?"\1|r"[^"]*"|""".*?"""|"(?:\\.|[^"\\])*"|'(?:\\.[^']*|[^'\\\n])'|//[^\n]*'''

def plain(source):
    """The program with comments removed and strings emptied, except what a string interpolates."""
    keep = lambda m: "" if m[0].startswith("//") else '""' if m[0][0] in "r'" else '"' + " ".join(re.findall(r"\$\{([^}]*)\}", m[0])) + '"'
    return re.sub(TOKEN, keep, source, flags=re.S)

def without_tests(source):
    """The program without its own test blocks, so that only the hidden tests count."""
    skip = [m.span() for m in re.finditer(TOKEN, source, re.S)]
    code = list(source)
    for x, y in skip: code[x:y] = " " * (y - x)
    code, cut = "".join(code), []
    for m in re.finditer(r"^[ \t]*(?:@\w+(?:\([^)]*\))?\s*)*test\b[^\S\n]+(?:\([^)]*\)\s*)?\{", code, re.M):
        depth, i = 1, m.end()
        while i < len(code) and depth: depth += {"{": 1, "}": -1}.get(code[i], 0); i += 1
        cut.append((m.start(), i))
    for x, y in reversed(cut): source = source[:x] + source[y:]
    return source

def packages(source):
    """Packages the program uses, and those whose name is also a local variable's."""
    code = plain(source)
    local = set(re.findall(r"\blet\s+(?:mut\s+)?([a-z]\w*)", code)) | set(re.findall(r"[(,|{]\s*(?:mut\s+|move\s+)?([a-z]\w*)\s*(?::|=>)", code)) | set(re.findall(r"\bfor\s+([a-z]\w*)\s+in\b", code))
    sure, unsure = set(), set()
    for path in re.findall(r"(?<![\w.])([a-z]\w*(?:\.[a-z]\w*)*)\.", code):
        parts = path.split(".")
        name = next((n for k in range(len(parts), 0, -1) if (n := ".".join(parts[:k])) in DIRS), None)
        if name: (unsure if parts[0] in local and not re.search(rf"(?<![\w.]){parts[0]}\.[A-Z]", code) else sure).add(name)
    return sure, unsure - sure

def run(job):
    """Without the unsure packages first, and with them if the compiler refuses that."""
    sure, unsure = packages(without_tests(job[1].read_text(encoding="utf-8")))
    result = attempt(job, sorted(sure))
    if result["result"] == "refused" and unsure:
        again = attempt(job, sorted(sure | unsure))
        if again["result"] != "refused": result = again
    return result

def attempt(job, used):
    task, program = job
    root = BASE / "w" / f"{task.name}-{program.stem}"; (root / "app/src").mkdir(parents=True)
    source = without_tests(program.read_text(encoding="utf-8"))
    need, queue = set(), list(used)
    while queue:
        n = queue.pop()
        if n not in need: need.add(n); queue += deps(n)
    tops = {DIRS[n].relative_to(PKG).parts[0] for n in need}
    for t in tops: shutil.copytree(PKG / t, root / "pkg" / t)
    members = sorted("pkg/" + DIRS[n].relative_to(PKG).as_posix() for n in need)
    (root / "workspace.blood").write_text("Workspace { members: [" + ", ".join(f'"{m}"' for m in ["app", *members]) + "] }\n")
    (root / "app/package.blood").write_text('Package { name: "app", deps: [' + ", ".join(f'Dep {{ name: "{n}" }}' for n in used) + "] }\n")
    (root / "app/src/app.blood").write_text(source, encoding="utf-8")
    tests = task / "tests.blood"
    if tests.exists(): shutil.copy(tests, root / "app/src/app_tests.blood")
    env = {**ENV, "HOME": str(root / "home")}; (root / "home").mkdir()
    try:
        p = subprocess.run(["blood", "test" if tests.exists() else "check", "app"], cwd=root, env=env, capture_output=True, text=True, timeout=50)
        out, code = p.stdout + p.stderr, p.returncode
    except subprocess.TimeoutExpired:
        out, code = "timed out after 50 s", 124
    hidden = len(re.findall(r'^\s*test\s+"', tests.read_text(encoding="utf-8"), re.M)) if tests.exists() else 0
    n = {k: int(v) for k, v in re.findall(r"\b(picked|passed|failed|refused)=(\d+)", out)}
    if code == 124: result = "timeout"
    elif not tests.exists(): result = "refused" if code else "compiles"
    elif code == 0 and hidden and n.get("passed") == n.get("picked") == hidden: result = "pass"
    elif n.get("failed"): result = "fail"
    elif code == 0: result = "count-mismatch"
    else: result = "refused"
    shutil.rmtree(root, ignore_errors=True)
    return {"task": task.name, "program": program.stem, "result": result, "packages": used, **n, "output": out if len(out) <= 8000 else out[:6000] + "\n[...]\n" + out[-2000:]}

jobs = [(t, p) for t in sorted(work.iterdir()) for p in [t / "reference.blood", *sorted((t / "wrong").glob("*.blood"))] if p.exists()]
with ThreadPoolExecutor(2) as pool:
    for r in pool.map(run, jobs): print(json.dumps(r), flush=True)
