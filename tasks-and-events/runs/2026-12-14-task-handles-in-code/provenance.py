"""Record the exact source of everything a batch runs with. Run in WSL before a batch, with either build's venv.

Usage: provenance.py OUT_JSON

Nothing here runs in a container, so this is the record of what ran: the machine, both client builds and their
installed packages, the server build, the runner files, and what the job's unpinned parts resolve to today
(the uv image tag, the newest torch on the PyTorch CPU index, the dataset) and the router's providers.
"""

import hashlib
import json
import os
import platform
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

W = Path("/var/tmp/task-streams")
E = W / "exp" / "task-handles-in-code"
# th.sh sets RUNNER_DIR to this folder in the repo, since the script runs from a copy.
RUNNER = Path(os.environ["RUNNER_DIR"])
REPO = RUNNER.parents[2]
BUILDS = {"fa-cg-handle": "exp/cg-handle", "fa-th-typed": "exp/th-typed"}
SERVER = W / "hf-server-cg"
PACKAGES = ["fast-agent-mcp", "mcp", "pydantic-monty", "huggingface_hub", "openai", "anthropic", "httpx", "pydantic"]
MODELS = ["deepseek-ai/DeepSeek-V4.1-Flash-1017", "Qwen/Qwen4-35B-A3B", "zai-org/GLM-5.3-Flash"]
PROVIDER = "deepinfra"
UV_IMAGE = ("astral-sh/uv", "python3.12-bookworm")
DATA_URL = "https://raw.githubusercontent.com/karpathy/char-rnn/master/data/tinyshakespeare/input.txt"


def sh(*args, cwd=None) -> str:
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    return (r.stdout or r.stderr).strip()


def sha(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def fetch(url: str, headers: dict | None = None, method: str = "GET") -> tuple[bytes, dict]:
    req = urllib.request.Request(url, headers=headers or {}, method=method)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read(), dict(r.headers)


def git(path: Path) -> dict:
    return {
        "head": sh("git", "rev-parse", "HEAD", cwd=path),
        "describe": sh("git", "describe", "--tags", "--always", cwd=path),
        "dirty_files": [line for line in sh("git", "status", "--porcelain", cwd=path).splitlines() if line],
        "commit_time": sh("git", "log", "-1", "--format=%cI", cwd=path),
    }


def build(name: str, ref: str) -> dict:
    path = W / name
    py = path / ".venv" / "bin" / "python"
    probe = (
        "import importlib.metadata as m, json, sys, fast_agent, pydantic_monty, pathlib\n"
        f"pk = {PACKAGES!r}\n"
        "out = {'python': sys.version.split()[0], 'packages': {}}\n"
        "for p in pk:\n"
        "    try: out['packages'][p] = m.version(p)\n"
        "    except Exception as e: out['packages'][p] = None\n"
        "out['fast_agent_file'] = fast_agent.__file__\n"
        "d = pathlib.Path(pydantic_monty.__file__).parent\n"
        "out['monty_binaries'] = sorted(str(x.name) for x in d.glob('*.so'))\n"
        "print(json.dumps(out))\n"
    )
    info = json.loads(sh(str(py), "-c", probe))
    monty_dir = Path(sh(str(py), "-c", "import pydantic_monty,os;print(os.path.dirname(pydantic_monty.__file__))"))
    info["monty_binary_sha256"] = {n: sha(monty_dir / n) for n in info.pop("monty_binaries")}
    info["fast_agent_from_build"] = info["fast_agent_file"].startswith(str(path))
    return {"ref": ref, **git(path), "uv_lock_sha256": sha(path / "uv.lock"),
            "uv_lock_matches_commit": sh("git", "diff", "--quiet", "HEAD", "--", "uv.lock", cwd=path) == "", **info}


def server() -> dict:
    node = sh("bash", "-lc", f'export NVM_DIR="$HOME/.nvm"; . "$NVM_DIR/nvm.sh"; cd {SERVER}; node -v; pnpm -v')
    dist = SERVER / "packages" / "mcp" / "dist" / "jobs" / "jobs-tool.js"
    sdk = sorted(p.name for p in SERVER.glob("node_modules/.pnpm/@modelcontextprotocol+*"))
    info = git(SERVER)
    return {**info, "node_and_pnpm": node.splitlines(), "pnpm_lock_sha256": sha(SERVER / "pnpm-lock.yaml"),
            "mcp_sdk": sdk,
            "dist_built_after_commit": dist.exists() and dist.stat().st_mtime >= int(sh("git", "log", "-1", "--format=%ct", cwd=SERVER)),
            "dist_has_blocking_text": dist.exists() and "a run or uv call can stay pending" in dist.read_text()}


def remote_heads() -> dict:
    return {
        "fast-agent v0.10.83 upstream": sh("git", "ls-remote", "https://github.com/evalstate/fast-agent", "refs/tags/v0.10.83^{}", "refs/tags/v0.10.83"),
        "olaservo/fast-agent exp/cg-handle": sh("git", "ls-remote", "https://github.com/olaservo/fast-agent", "refs/heads/exp/cg-handle"),
        "olaservo/fast-agent exp/th-typed": sh("git", "ls-remote", "https://github.com/olaservo/fast-agent", "refs/heads/exp/th-typed"),
        "olaservo/hf-mcp-server exp/coroutines-guidance": sh("git", "ls-remote", "https://github.com/olaservo/hf-mcp-server", "refs/heads/exp/coroutines-guidance"),
    }


def runner() -> dict:
    files = {}
    for p in sorted(RUNNER.glob("*")):
        if p.is_file() and p.suffix in {".py", ".sh", ".txt"}:
            here = E / p.name
            if here.exists():
                files[p.name] = {"repo": sha(p), "wsl": sha(here), "same": sha(p) == sha(here)}
    return {"repo": git(REPO), "files": files}


def job_inputs() -> dict:
    out = {}
    try:
        repo, tag = UV_IMAGE
        token = json.loads(fetch(f"https://ghcr.io/token?scope=repository:{repo}:pull")[0])["token"]
        accept = "application/vnd.oci.image.index.v1+json,application/vnd.docker.distribution.manifest.list.v2+json"
        _, h = fetch(f"https://ghcr.io/v2/{repo}/manifests/{tag}", {"Authorization": f"Bearer {token}", "Accept": accept}, "HEAD")
        out["uv_image"] = {"ref": f"ghcr.io/{repo}:{tag}", "digest": h.get("Docker-Content-Digest") or h.get("docker-content-digest")}
    except Exception as exc:
        out["uv_image"] = {"error": repr(exc)}
    try:
        page = fetch("https://download.pytorch.org/whl/cpu/torch/")[0].decode()
        import re
        wheels = re.findall(r"torch-([0-9][0-9.]*)(?:%2B|\+)cpu-cp312-cp312-manylinux[^\"<]*x86_64\.whl", page)
        key = lambda v: [int(x) for x in v.split(".") if x.isdigit()]
        out["torch_newest_cp312_cpu"] = max(set(wheels), key=key) if wheels else None
    except Exception as exc:
        out["torch_newest_cp312_cpu"] = repr(exc)
    try:
        out["dataset_sha256"] = hashlib.sha256(fetch(DATA_URL)[0]).hexdigest()
    except Exception as exc:
        out["dataset_sha256"] = repr(exc)
    return out


def router() -> dict:
    data = json.loads(fetch("https://router.huggingface.co/v1/models")[0])["data"]
    out = {}
    for m in data:
        if m["id"] in MODELS:
            p = next((p for p in m.get("providers", []) if p.get("provider") == PROVIDER), None)
            out[m["id"]] = {k: p.get(k) for k in ("status", "supports_tools", "pricing", "context_length")} if p else None
    return out


def direct_apis() -> dict:
    """Whether each direct API serves its model. Keys are read from the environment and never recorded."""
    out = {}
    for name, url, headers in [
        ("claude-haiku-5-5", "https://api.anthropic.com/v1/models/claude-haiku-5-5",
         {"x-api-key": os.environ.get("ANTHROPIC_API_KEY", ""), "anthropic-version": "2023-06-01"}),
        ("claude-sonnet-5-5", "https://api.anthropic.com/v1/models/claude-sonnet-5-5",
         {"x-api-key": os.environ.get("ANTHROPIC_API_KEY", ""), "anthropic-version": "2023-06-01"}),
        ("gpt-6-luna", "https://api.openai.com/v1/models/gpt-6-luna",
         {"Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', '')}"}),
    ]:
        try:
            body = json.loads(fetch(url, headers)[0])
            out[name] = {"served": True, "id": body.get("id"), "created": body.get("created") or body.get("created_at")}
        except Exception as exc:
            out[name] = {"served": False, "error": type(exc).__name__ + " " + str(getattr(exc, "code", ""))}
    return out


def main() -> None:
    rec = {
        "recorded_unix": round(time.time()),
        "machine": {"platform": platform.platform(), "os": sh("bash", "-c", ". /etc/os-release; echo $PRETTY_NAME"),
                    "hostname_windows": os.environ.get("WSL_DISTRO_NAME")},
        "builds": {n: build(n, r) for n, r in BUILDS.items()},
        "server": server(),
        "remote_heads": remote_heads(),
        "runner": runner(),
        "job_inputs": job_inputs(),
        "router": router(),
        "direct_apis": direct_apis(),
    }
    Path(sys.argv[1]).write_text(json.dumps(rec, indent=1), encoding="utf-8")
    problems = []
    for n, b in rec["builds"].items():
        if b["dirty_files"]:
            problems.append(f"{n} has local changes")
        if not b["fast_agent_from_build"]:
            problems.append(f"{n} imports fast_agent from outside the build")
        if not b["uv_lock_matches_commit"]:
            problems.append(f"{n} uv.lock differs from its commit")
    if rec["server"]["dirty_files"]:
        problems.append("server has local changes")
    if not rec["server"]["dist_built_after_commit"] or not rec["server"]["dist_has_blocking_text"]:
        problems.append("server dist is not built from its commit")
    for f, v in rec["runner"]["files"].items():
        if not v["same"]:
            problems.append(f"runner file {f} differs between repo and WSL")
    for m, v in rec["direct_apis"].items():
        if not v["served"]:
            problems.append(f"{m} not served by its API: {v['error']}")
    print(json.dumps({"problems": problems}, indent=1))


if __name__ == "__main__":
    main()
