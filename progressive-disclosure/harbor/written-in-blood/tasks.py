"""The requests, and the score of an answer: the hidden tests, run on the program in the scorer's container.

BLOOD_DIR has to be set for scoring. See scorer.py.
"""

import io
import json
import subprocess
import sys
import tarfile
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "image")]
import scorer  # noqa: E402
from program import extract  # noqa: E402

TASKS = {
    folder.name: ((folder / "request.md").read_text(encoding="utf-8"),)
    for folder in sorted((HERE / "tasks").iterdir()) if not folder.name.startswith("example")
}


@cache
def score(task: str, answer: str) -> dict:
    program = extract(answer)
    if not program.strip():
        return {"result": "unanswered"}
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        for name, data in (("reference.blood", program.encode()), ("tests.blood", (HERE / "tasks" / task / "tests.blood").read_bytes())):
            info = tarfile.TarInfo(f"{task}/{name}")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    done = subprocess.run(scorer.command(), input=buf.getvalue(), capture_output=True, timeout=300)
    if done.returncode:
        raise RuntimeError("the scorer failed: " + done.stderr.decode(errors="replace")[-400:])
    return json.loads(done.stdout.decode().splitlines()[-1])


def correct(task: str, answer: str) -> bool:
    return score(task, answer)["result"] == "pass"
