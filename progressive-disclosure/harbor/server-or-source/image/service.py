"""Runs the Blood compiler for an agent that cannot read it. Listens on a socket and keeps a copy of the agent's package.

A request is a line of JSON {args, size} and a tar of the package. The answer is a line of JSON {code, output, size} and a tar
of the files the command changed. The compiler's own folder in the package, `.blood`, is never sent back.
"""

import io
import json
import os
import re
import shutil
import socket
import subprocess
import tarfile
from pathlib import Path

SOCKET, WORK = "/tmp/blood.sock", Path("/opt/keeper/work/app")
ALLOWED = {"check", "test", "run", "build", "lint", "pkg", "--version", "-V", "--help", "-h"}
TIMEOUT = 120


def files() -> dict[str, bytes]:
    return {p.relative_to(WORK).as_posix(): p.read_bytes() for p in WORK.rglob("*") if p.is_file() and not p.is_symlink() and ".blood" not in p.relative_to(WORK).parts}


def update(data: bytes) -> None:
    """Makes the copy the same as the agent's package. A file that did not change keeps its time, for the compiler's cache."""
    sent = {}
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        for member in tar:
            if member.isfile() and ".." not in Path(member.name).parts and not member.name.startswith("/"):
                sent[member.name] = tar.extractfile(member).read()
    have = files()
    for name in have.keys() - sent.keys():
        (WORK / name).unlink()
    for name, content in sent.items():
        if have.get(name) != content:
            (WORK / name).parent.mkdir(parents=True, exist_ok=True)
            (WORK / name).write_bytes(content)


def answer(args: list[str], data: bytes) -> tuple[int, str, bytes]:
    if args and args[0] not in ALLOWED:
        return 2, f"blood: `{args[0]}` is not available on this machine\n", b""
    if args[:2] == ["pkg", "add"] and "--offline" not in args:
        args = [*args, "--offline"]
    update(data)
    before = files()
    try:
        done = subprocess.run(["blood", *args], cwd=WORK, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=TIMEOUT)
        code, output = done.returncode, done.stdout.decode(errors="replace")
    except subprocess.TimeoutExpired as error:
        code, output = 124, (error.stdout or b"").decode(errors="replace") + f"\nblood: stopped after {TIMEOUT} seconds\n"
    after, buf = files(), io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        for name, content in after.items():
            if before.get(name) != content:
                info = tarfile.TarInfo(name)
                info.size, info.mode = len(content), 0o755 if os.access(WORK / name, os.X_OK) else 0o644
                tar.addfile(info, io.BytesIO(content))
    return code, output.replace(str(WORK), "/work/app"), buf.getvalue()


shutil.rmtree(WORK, ignore_errors=True)
WORK.mkdir(parents=True)
server = socket.socket(socket.AF_UNIX)
server.bind(SOCKET)
os.chmod(SOCKET, 0o666)
server.listen()
if os.fork():
    os._exit(0)
while True:
    connection, _ = server.accept()
    try:
        with connection, connection.makefile("rwb") as stream:
            request = json.loads(stream.readline())
            code, output, changed = answer(request["args"], stream.read(request["size"]))
            stream.write(json.dumps({"code": code, "output": output, "size": len(changed)}).encode() + b"\n" + changed)
    except (OSError, ValueError, KeyError, tarfile.TarError):
        continue
