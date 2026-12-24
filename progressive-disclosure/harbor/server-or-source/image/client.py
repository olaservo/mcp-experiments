#!/usr/local/bin/python3 -I
"""The `blood` command. Sends the package it is run in to the compiler's service and writes back what changed."""
import io, json, os, socket, sys, tarfile, time
from pathlib import Path

args = sys.argv[1:]
root = next((p for p in [Path.cwd(), *Path.cwd().parents] if (p / "package.blood").exists()), None)
if root is None and args and args[0] not in ("--version", "-V", "--help", "-h") and "-h" not in args:
    sys.exit("blood: no package.blood in this folder or above it. The package is in /work/app.")
buf, total = io.BytesIO(), 0
with tarfile.open(fileobj=buf, mode="w") as tar:
    for path in sorted(root.rglob("*")) if root else []:
        name = path.relative_to(root)
        if path.is_file() and not {".blood", ".git"} & set(name.parts):
            total += path.stat().st_size
            if total > 50_000_000:
                sys.exit("blood: the package folder is over 50 MB")
            tar.add(path, name.as_posix())
start, data = time.time(), buf.getvalue()
connection = socket.socket(socket.AF_UNIX)
connection.connect("/tmp/blood.sock")
with connection, connection.makefile("rwb") as stream:
    stream.write(json.dumps({"args": args, "size": len(data)}).encode() + b"\n" + data)
    stream.flush()
    reply = json.loads(stream.readline())
    changed = stream.read(reply["size"])
if changed and root:
    with tarfile.open(fileobj=io.BytesIO(changed)) as tar:
        tar.extractall(root, filter="data")
try:
    with open("/logs/agent/blood.jsonl", "a") as log:
        log.write(json.dumps({"at": start, "seconds": round(time.time() - start, 2), "args": args, "code": reply["code"]}) + "\n")
except OSError:
    pass
sys.stdout.write(reply["output"])
sys.exit(reply["code"])
