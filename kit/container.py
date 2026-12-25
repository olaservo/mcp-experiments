"""Harbor plug-ins: an agent that runs one command in the trial's container, and a verifier that scores outside it."""

import asyncio
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

from harbor.agents.base import BaseAgent
from harbor.models.verifier.result import VerifierResult
from harbor.verifier.base import BaseVerifier

LOGS = "/logs/agent"


def load(path: str):
    """Import a Python file that may have neighbours it imports or reads."""
    sys.path.insert(0, str(Path(path).parent))
    spec = importlib.util.spec_from_file_location(Path(path).stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def on_host(host: dict, step: str, **values) -> str:
    """Runs one of the experiment's [host] commands, outside every container, and returns what it printed."""
    command = host[step].format(**values)
    done = await asyncio.to_thread(subprocess.run, command, shell=True, cwd=host["cwd"], capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError(f"the host {step} command exited with {done.returncode}: {(done.stderr or done.stdout)[-600:]}")
    return done.stdout


async def in_container(environment, commands: dict[str, str]) -> dict[str, str]:
    """Runs a tasks module's `before` or `after` commands in the trial's container and returns what each printed."""
    printed = {}
    for name, command in commands.items():
        done = await environment.exec(command)
        if done.return_code:
            raise RuntimeError(f"the {name} command exited with {done.return_code}: {(done.stderr or done.stdout or '')[-600:]}")
        printed[name] = done.stdout or ""
    return printed


class CommandAgent(BaseAgent):
    """Puts the question in /logs/agent/question.txt and runs `command`, which writes /logs/agent/row.json."""

    DEFAULT_SETUP_TIMEOUT_SEC = 600

    def __init__(
        self, *args, command: str, env: dict | None = None, key: str | None = None, upload: str | None = None,
        secrets: list[str] | None = None, host: dict | None = None, tasks: str | None = None, **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.tasks = tasks
        self.command, self.env, self.key, self.upload = command, env or {}, key, upload
        self.secrets, self.host = secrets or [], host or {}

    @staticmethod
    def name() -> str:
        return "command"

    def version(self) -> str:
        return "1"

    async def setup(self, environment) -> None:
        if self.upload:
            await environment.upload_file(self.upload, f"/tmp/{Path(self.upload).name}")
        # The trial's folder names its task.
        trial = self.logs_dir.parent
        task = json.loads((trial / "config.json").read_text(encoding="utf-8"))["task"]["path"]
        meta = tomllib.loads((Path(task) / "task.toml").read_text(encoding="utf-8")).get("metadata", {})
        # A task with `plant` set has state to put in place first.
        if self.host.get("prepare") and meta.get("plant"):
            await on_host(self.host, "prepare", task=meta["plant"], trial=trial.name)
        module, ident = load(self.tasks) if self.tasks else None, meta.get("plant") or meta.get("id")
        if hasattr(module, "before") and ident in module.TASKS:
            # Kept in the trial's folder, which the container does not see.
            (trial / "before.json").write_text(json.dumps(await in_container(environment, module.before(ident))), encoding="utf-8")

    async def run(self, instruction, environment, context) -> None:
        with tempfile.TemporaryDirectory() as folder:
            question = Path(folder) / "question.txt"
            question.write_text(instruction, encoding="utf-8")
            question.chmod(0o644)
            await environment.upload_file(question, f"{LOGS}/question.txt")
        # Keys come from this process and go to the command only, so Harbor never writes them to a job file.
        env = self.env | {name: os.environ[name] for name in [*self.secrets, *([self.key] if self.key else [])]}
        done = await environment.exec(f"{self.command} > {LOGS}/output.log 2>&1", env=env)
        if done.return_code:
            raise RuntimeError(f"the trial command exited with {done.return_code}, see agent/output.log")


class OutsideVerifier(BaseVerifier):
    """Scores on the host, so no key to the answers is ever in a container.

    A task with `plant` set is scored by the experiment's [host] score command, which prints JSON with `pass`.
    A tasks module with `after` has commands run in the container once the agent has ended, and its `verdict` decides.
    Any other task is scored from row.json. A scripted trial passes on what its saved files show.
    """

    def __init__(self, *, tasks: str | None = None, host: dict | None = None, **kwargs):
        super().__init__(**kwargs)
        self.tasks, self.host = tasks, host or {}

    async def verify(self) -> VerifierResult:
        logs = self.trial_paths.agent_dir
        row = json.loads((logs / "row.json").read_text(encoding="utf-8"))
        meta = self.task.config.metadata
        score = None
        if meta.get("plant") and self.host.get("score"):
            score = json.loads(await on_host(self.host, "score", task=meta["plant"], trial=logs.parent.name, logs=logs))
        module, ident = load(self.tasks), meta.get("plant") or meta["id"]
        if hasattr(module, "after") and ident in module.TASKS:
            first = json.loads((logs.parent / "before.json").read_text(encoding="utf-8"))
            score = module.verdict(ident, first, await in_container(self.environment, module.after(ident)), logs)
        if score is not None:
            (logs / "score.json").write_text(json.dumps(score, indent=1) + "\n", encoding="utf-8")
        if "expect" in meta:
            seen = "".join((logs / name).read_text(encoding="utf-8") for name in ("history.json", "surface.json") if (logs / name).exists())
            ok = all(e in seen for e in meta["expect"]) and not any(e in seen for e in meta.get("absent", []))
            if "passes" in meta:
                ok = ok and score is not None and score["pass"] == meta["passes"]
            ok = ok and all(e in json.dumps(score) for e in meta.get("shows", []))
        elif score is not None:
            ok = score["pass"]
        else:
            ok = row["ok"] if "ok" in row else load(self.tasks).correct(meta["id"], row["answer"])
        return VerifierResult(rewards={"reward": int(ok)})
