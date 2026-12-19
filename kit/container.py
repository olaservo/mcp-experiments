"""Harbor plug-ins: an agent that runs one command in the trial's container, and a verifier that scores outside it."""

import importlib.util
import json
import os
import sys
import tempfile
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


class CommandAgent(BaseAgent):
    """Puts the question in /logs/agent/question.txt and runs `command`, which writes /logs/agent/row.json."""

    def __init__(self, *args, command: str, env: dict | None = None, key: str | None = None, upload: str | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.command, self.env, self.key, self.upload = command, env or {}, key, upload

    @staticmethod
    def name() -> str:
        return "command"

    def version(self) -> str:
        return "1"

    async def setup(self, environment) -> None:
        if self.upload:
            await environment.upload_file(self.upload, f"/tmp/{Path(self.upload).name}")

    async def run(self, instruction, environment, context) -> None:
        with tempfile.TemporaryDirectory() as folder:
            question = Path(folder) / "question.txt"
            question.write_text(instruction, encoding="utf-8")
            question.chmod(0o644)
            await environment.upload_file(question, f"{LOGS}/question.txt")
        # The key comes from this process and goes to the command only, so Harbor never writes it to a job file.
        env = self.env | ({self.key: os.environ[self.key]} if self.key else {})
        done = await environment.exec(f"{self.command} > {LOGS}/output.log 2>&1", env=env)
        if done.return_code:
            raise RuntimeError(f"the trial command exited with {done.return_code}, see agent/output.log")


class OutsideVerifier(BaseVerifier):
    """Scores row.json on the host, so no key to the answers is ever in a container."""

    def __init__(self, *, tasks: str | None = None, **kwargs):
        super().__init__(**kwargs)
        self.tasks = tasks

    async def verify(self) -> VerifierResult:
        row = json.loads((self.trial_paths.agent_dir / "row.json").read_text(encoding="utf-8"))
        meta = self.task.config.metadata
        if expect := meta.get("expect"):
            seen = (self.trial_paths.agent_dir / "history.json").read_text(encoding="utf-8")
            ok = all(e in seen for e in expect)
        else:
            ok = row["ok"] if "ok" in row else load(self.tasks).correct(meta["id"], row["answer"])
        return VerifierResult(rewards={"reward": int(ok)})
