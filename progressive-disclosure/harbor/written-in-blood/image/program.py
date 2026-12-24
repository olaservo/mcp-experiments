"""Takes the program out of an answer, and compiles it without any tests."""

import io
import json
import os
import re
import subprocess
import tarfile
import tempfile
from pathlib import Path

RUNNER = Path(__file__).with_name("runner.py")


def extract(answer: str) -> str:
    """The longest code block, or the whole answer when it has none."""
    blocks = re.findall(r"```[^\n]*\n(.*?)```", answer, re.S)
    return max(blocks, key=len) if blocks else answer


def compile_errors(program: str) -> str | None:
    """What the compiler says when it refuses the program, or None."""
    data, buf = program.encode(), io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        info = tarfile.TarInfo("program/reference.blood")
        info.size = len(data)
        tar.addfile(info, io.BytesIO(data))
    with tempfile.TemporaryDirectory() as folder:
        env = {"PATH": os.environ["PATH"], "RUNNER_DIR": folder}
        done = subprocess.run(["python3", "-I", str(RUNNER)], input=buf.getvalue(), capture_output=True, env=env, cwd=folder, timeout=150)
    if done.returncode:
        raise RuntimeError("the runner failed: " + done.stderr.decode(errors="replace")[-400:])
    result = json.loads(done.stdout.decode().splitlines()[-1])
    return result["output"].strip() if result["result"] == "refused" else None
