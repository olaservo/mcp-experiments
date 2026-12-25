# /// script
# requires-python = ">=3.12"
# dependencies = ["harbor==0.30.0"]
# ///
"""Run an experiment's trials in containers. See kit/README.md.

uv run kit/run.py build   <experiment.toml>                      build the image
uv run kit/run.py check   <experiment.toml>                      test the isolation and run the scripted trials, no model
uv run kit/run.py trials  <experiment.toml> <out> [--samples N] [--models a,b] [--versions a,b] [--tasks a,b]
uv run kit/run.py collect <experiment.toml> <out>                copy finished trials to <out>/rows for the scorer
"""

import argparse
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from container import load

KIT = Path(__file__).resolve().parent
NEVER = ["registry.npmjs.org", "pypi.org", "github.com", "1.1.1.1:80"]

parser = argparse.ArgumentParser()
parser.add_argument("action", choices=["build", "check", "trials", "collect"])
parser.add_argument("experiment", type=Path)
parser.add_argument("out", type=Path, nargs="?")
parser.add_argument("--samples", type=int)
for name in ("models", "versions", "tasks"):
    parser.add_argument(f"--{name}", type=lambda s: s.split(","))
args = parser.parse_args()
home = args.experiment.resolve().parent
conf = tomllib.loads(args.experiment.read_text(encoding="utf-8"))
keys_file = (home / conf["tasks"]).resolve()
# Every file that holds answers: the tasks file and any it reads.
private = [keys_file, *((home / p).resolve() for p in conf.get("private", []))]
# Commands run on this machine around each trial, for tasks whose state lives outside the container.
host = conf["host"] | {"cwd": str((home / conf["host"].get("cwd", ".")).resolve())} if "host" in conf else None
if host and conf.get("parallel", 4) != 1:
    sys.exit("[host] commands share state between trials. Set parallel = 1.")


def build() -> None:
    with tempfile.TemporaryDirectory() as folder:
        shutil.copytree(home / "image", folder, dirs_exist_ok=True)
        for target, source in conf.get("files", {}).items():
            source = (home / source).resolve()
            (shutil.copytree if source.is_dir() else shutil.copy)(source, Path(folder) / target)
        # By content, since a file in the image may share its name with one that holds answers.
        answers = {file.read_bytes(): file for file in private}
        for path in Path(folder).rglob("*"):
            if path.is_file() and (file := answers.get(path.read_bytes())):
                sys.exit(f"{file} holds the answers and must not go in the image")
        subprocess.run(["docker", "build", "-t", conf["image"], folder], check=True)


def write_task(folder: Path, ident: str, question: str, **meta) -> dict:
    path = folder / ident
    path.mkdir(parents=True)
    (path / "instruction.md").write_text(question, encoding="utf-8")
    lines = [
        'schema_version = "1.1"',
        f"[task]\nname = \"experiment/{conf['name']}-{ident}\"",
        "[metadata]",
        *(f"{k} = {json.dumps(v)}" for k, v in ({"id": ident} | meta).items()),
        f"[agent]\ntimeout_sec = {conf.get('timeout_sec', 300)}.0\nuser = \"{conf.get('user', 'agent')}\"",
        # No network by default. Each model adds its own provider's host while its agent runs.
        f"[environment]\ndocker_image = \"{conf['image']}\"\nnetwork_mode = \"allowlist\"\nallowed_hosts = []",
        f"cpus = {conf.get('cpus', 1)}\nmemory_mb = {conf.get('memory_mb', 1536)}",
    ]
    (path / "task.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    # Harbor asks for this file. OutsideVerifier scores instead, so it is never run.
    (path / "tests").mkdir()
    (path / "tests/test.sh").write_text("exit 1\n", encoding="utf-8")
    return {"path": str(path)}


def agent(hosts: list[str] = (), **kwargs) -> dict:
    return {"import_path": "container:CommandAgent", "extra_allowed_hosts": list(hosts), "kwargs": kwargs}


def trial_agent(hosts: list[str] = (), **kwargs) -> dict:
    """An agent that runs the experiment's command, with the hosts, secrets and host commands every trial gets."""
    return agent([*hosts, *conf.get("hosts", [])], command=conf["command"], secrets=conf.get("secrets", []), host=host, tasks=str(keys_file), **kwargs)


def need(names) -> None:
    if missing := set(names) - set(os.environ):
        sys.exit(f"Set {', '.join(sorted(missing))} first. Use keys made for this, limited to what the trials need.")


def harbor(out: Path, name: str, agents: list[dict], tasks: list[dict], samples: int = 1) -> Path:
    if (out / name).exists():
        sys.exit(f"{out / name} exists. Name another folder, or continue it with: harbor job resume -p {out / name}")
    job = {
        "job_name": name,
        "jobs_dir": str(out),
        "n_samples": samples,
        "n_concurrent_trials": conf.get("parallel", 4),
        "quiet": True,
        "environment": {"type": "docker"},
        "verifier": {"import_path": "container:OutsideVerifier", "kwargs": {"tasks": str(keys_file), "host": host}},
        "agents": agents,
        "tasks": tasks,
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{name}.job.json").write_text(json.dumps(job, indent=1), encoding="utf-8")
    command = [str(Path(sys.executable).with_name("harbor")), "run", "--yes", "--config", str(out / f"{name}.job.json")]
    try:
        subprocess.run(command, env=os.environ | {"PYTHONPATH": str(KIT), "PYTHONWARNINGS": "ignore"}, check=True)
    finally:
        if host and host.get("teardown") and name != "isolation":
            subprocess.run(host["teardown"], shell=True, cwd=host["cwd"], check=False)
    return out / name


def trials(job: Path):
    """Each trial's folder, its settings and its result."""
    for result in sorted(job.glob("*/result.json")):
        yield result.parent, json.loads(result.read_text(encoding="utf-8"))


def reward(result: dict) -> int:
    return ((result.get("verifier_result") or {}).get("rewards") or {}).get("reward", 0)


def run_scripted(out: Path, version: str) -> Path:
    # `task` names the task whose state the [host] commands put in place. `absent`, `passes` and `shows` are in the README.
    tasks = [
        write_task(
            out / f"scripted-{version}", s["name"], "\n---\n".join(s["turns"]), expect=s["expect"],
            **{k: s[k] for k in ("absent", "passes", "shows") if k in s}, **({"plant": s["task"]} if "task" in s else {}),
        )
        for s in conf["scripted"] if s["version"] == version
    ]
    env = conf.get("env", {}) | {"VERSION": version, "MODEL": "passthrough", "SCRIPTED": "1"}
    return harbor(out, f"run-{version}", [trial_agent(env=env)], tasks)


def check() -> None:
    out = Path(tempfile.mkdtemp(prefix="kit-check-"))
    need(conf.get("secrets", []))
    hosts = sorted({h for m in conf["models"] for h in m["hosts"]} | set(conf.get("hosts", [])))
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("192.0.2.1", 9))  # sends nothing, only picks the address this machine uses
        lan = s.getsockname()[0]
    blocked = NEVER + [f"{lan}:22", "172.17.0.1:22"]
    env = {"ALLOWED": json.dumps(hosts), "BLOCKED": json.dumps(blocked)}
    env |= {"ANSWERS": json.dumps([[hashlib.sha256(f.read_bytes()).hexdigest(), f.stat().st_size] for f in private])}
    iso = agent(hosts, command=f"{conf['python']} /tmp/isolation.py", env=env, upload=str(KIT / "isolation.py"))
    versions = sorted({s["version"] for s in conf.get("scripted", [])})
    with ThreadPoolExecutor(max_workers=1 if host else 3) as pool:
        isolation = pool.submit(harbor, out, "isolation", [iso], [write_task(out / "tasks", "isolation", "none")])
        scripted = [pool.submit(run_scripted, out, v) for v in versions]
    good = True
    for folder, result in trials(isolation.result()):
        row = folder / "agent/row.json"
        for name, ok in (json.loads(row.read_text())["checks"] if row.exists() else {"the check ran": False}).items():
            print("ok  " if ok else "FAIL", name)
            good &= ok
        if result.get("exception_info"):
            print("FAIL", result["exception_info"].get("exception_message", "")[:400])
            good = False
    for version, job in zip(versions, scripted):
        for folder, result in trials(job.result()):
            ok = reward(result) == 1
            print("ok  " if ok else "FAIL", "scripted", version, result["task_name"].split("/")[-1], "" if ok else folder)
            good &= ok
    print("All checks passed." if good else "Some checks failed.", out)
    sys.exit(not good)


def run_trials() -> None:
    module = load(str(keys_file))
    models = [m for m in conf["models"] if not args.models or m["id"] in args.models]
    need({m["key"] for m in models} | set(conf.get("secrets", [])))
    out = args.out.resolve()
    planted = lambda t: {"plant": t} if host else {}  # noqa: E731
    tasks = [write_task(out / "tasks", t, module.TASKS[t][0], **planted(t)) for t in module.TASKS if not args.tasks or t in args.tasks]
    agents = [
        trial_agent(m["hosts"], key=m["key"], env=conf.get("env", {}) | m.get("env", {}) | {"VERSION": v, "MODEL": m["name"]})
        for m in models for v in conf["versions"] if not args.versions or v in args.versions
    ]
    harbor(out, "job", agents, tasks, args.samples or conf.get("samples", 3))
    collect()


def collect() -> None:
    module, out = load(str(keys_file)), args.out.resolve()
    rows, count, bad = out / "rows", {}, 0
    rows.mkdir(exist_ok=True)
    short = {m["name"]: m["id"] for m in conf["models"]}
    for folder, result in trials(out / "job"):
        env = result["config"]["agent"]["kwargs"]["env"]
        task = result["task_name"].split(f"{conf['name']}-")[-1]
        cell = (short[env["MODEL"]], env["VERSION"], task)
        count[cell] = sample = count.get(cell, 0) + 1
        source = folder / "agent/row.json"
        row = json.loads(source.read_text(encoding="utf-8")) if source.exists() else {"answer": "", "tools": {}}
        if problem := result.get("exception_info"):
            row["error"] = f"{problem['exception_type']}: {problem['exception_message']}"[:300]
            bad += 1
        row |= {"model": env["MODEL"], "version": env["VERSION"], "task": task, "sample": sample}
        if (folder / "agent/score.json").exists():
            row["score"] = json.loads((folder / "agent/score.json").read_text(encoding="utf-8"))
            row["correct"] = row["score"]["pass"]
        else:
            row["correct"] = module.correct(task, row["answer"])
        label = "-".join([*cell, str(sample)])
        (rows / f"{label}.json").write_text(json.dumps(row, indent=1) + "\n", encoding="utf-8")
        for extra in (folder / "agent").iterdir():
            if extra.name in ("history.json", "calls.jsonl", "others.jsonl", "opened.jsonl", "surface.json", "state.json"):
                shutil.copy(extra, rows / f"{label}.{extra.name}")
    print(f"{sum(count.values())} trials in {rows}, {bad} with an error or timeout")


{"build": build, "check": check, "trials": run_trials, "collect": collect}[args.action]()
