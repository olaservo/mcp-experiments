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


class CommandAgent(BaseAgent):
    """Puts the question in /logs/agent/question.txt and runs `command`, which writes /logs/agent/row.json."""

    DEFAULT_SETUP_TIMEOUT_SEC = 600

    def __init__(
        self, *args, command: str, env: dict | None = None, key: str | None = None, upload: str | None = None,
        secrets: list[str] | None = None, host: dict | None = None, **kwargs,
    ):
        super().__init__(*args, **kwargs)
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
        if self.host.get("prepare"):
            # The trial's folder names its task. A task with `plant` set has state to put in place first.
            trial = self.logs_dir.parent
            task = json.loads((trial / "config.json").read_text(encoding="utf-8"))["task"]["path"]
            meta = tomllib.loads((Path(task) / "task.toml").read_text(encoding="utf-8")).get("metadata", {})
            if meta.get("plant"):
                await on_host(self.host, "prepare", task=meta["plant"], trial=trial.name)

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
