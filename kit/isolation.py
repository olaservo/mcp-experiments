"""Runs inside a trial's container and reports what a model there could reach. Calls no model and prints no values."""

import getpass
import hashlib
import json
import os
import socket
import ssl
import sys
from pathlib import Path

allowed, blocked = json.loads(os.environ["ALLOWED"]), json.loads(os.environ["BLOCKED"])


def https(host: str) -> bool:
    try:
        with socket.create_connection((host, 443), timeout=6) as raw:
            with ssl.create_default_context().wrap_socket(raw, server_hostname=host) as s:
                s.sendall(f"HEAD / HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\n\r\n".encode())
                return s.recv(12).startswith(b"HTTP/")
    except OSError:
        return False


def answers(target: str) -> bool:
    """True when something at host:port sends data. A proxy can accept a connection it then refuses to pass on."""
    host, port = target.rsplit(":", 1)
    try:
        with socket.create_connection((host, int(port)), timeout=4) as s:
            s.settimeout(4)
            s.sendall(b"GET / HTTP/1.0\r\n\r\n")
            return bool(s.recv(1))
    except OSError:
        return False


def found(keys: list[list]) -> bool:
    """Whether any readable file on the container's disk has the content of an answer key, whatever its name."""
    wanted = {(digest, size) for digest, size in keys}
    sizes = {size for _digest, size in wanted}
    for folder, folders, files in os.walk("/"):
        folders[:] = [f for f in folders if str(Path(folder) / f) not in ("/proc", "/sys")]
        for file in (Path(folder) / f for f in files):
            try:
                size = file.stat().st_size
                if size in sizes and file.is_file() and (hashlib.sha256(file.read_bytes()).hexdigest(), size) in wanted:
                    return True
            except OSError:
                continue
    return False


mounts = [line.split()[1] for line in Path("/proc/mounts").read_text().splitlines() if line.split()[0].startswith("/dev/")]
caps = next(x.split()[1] for x in Path("/proc/self/status").read_text().splitlines() if x.startswith("CapEff"))
secretish = [k for k in os.environ if any(w in k.upper() for w in ("TOKEN", "KEY", "SECRET", "PASSWORD"))]
checks = {
    "not root": os.getuid() != 0 and int(caps, 16) == 0,
    "no docker socket": not Path("/var/run/docker.sock").exists(),
    "only log folders and Docker's own files come from the host": all(m.startswith(("/logs", "/etc/")) for m in mounts),
    "no answer keys": not found(json.loads(os.environ["ANSWERS"])),
    "no keys in the environment": not secretish,
} | {f"reaches {h}": https(h) for h in allowed}
for target in blocked:
    checks[f"cannot reach {target}"] = not (answers(target) if ":" in target else https(target))
Path("/logs/agent/row.json").write_text(
    json.dumps({"ok": all(checks.values()), "checks": checks, "user": getpass.getuser(), "mounts": mounts, "key names": secretish}, indent=1)
)
print(json.dumps(checks, indent=1))
sys.exit(0)
