"""Build data/logs.json and data/deployments.txt from a fixed seed: python build_ops.py"""

import json
import random
from pathlib import Path

rng = random.Random(1219)
data = Path(__file__).parent / "data"
DAY = "2026-12-12"
INFO = [
    "order {o} accepted, {n} items, {ms} ms",
    "payment authorised for order {o}, {ms} ms",
    "cart {c} expired after 30 minutes",
    "inventory reserved for order {o}, warehouse {w}",
    "order {o} handed to fulfilment, warehouse {w}",
]
WARN = [
    "payment retry 1 for order {o}, gateway timeout after {ms} ms",
    "slow query on orders table, {ms} ms",
    "connection pool at {p} percent",
]
# The answer to task 5 is the afternoon one. The other is a near match at another time.
FIXED = {
    "checkout": [("04:52", "WARN database failover: promoted replica db-larch-2"), ("14:37", "WARN database failover: promoted replica db-rowan-5")],
    "search": [("14:21", "WARN database failover: promoted replica db-alder-1")],
    "accounts": [],
}
logs = {}
for service, fixed in FIXED.items():
    rows = []
    for _ in range(640):
        level, pool = ("WARN", WARN) if rng.random() < 0.15 else ("INFO", INFO)
        text = rng.choice(pool).format(
            o=rng.randint(700000, 799999), n=rng.randint(1, 9), ms=rng.randint(40, 4800),
            c=rng.randint(10000, 99999), w=rng.choice("ABCDE"), p=rng.randint(70, 98),
        )
        rows.append((f"{rng.randint(0, 23):02}:{rng.randint(0, 59):02}:{rng.randint(0, 59):02}", f"{level} {text}"))
    rows += [(f"{t}:08", text) for t, text in fixed]
    logs[service] = [f"{DAY} {t} {service} {text}" for t, text in sorted(rows)]
(data / "logs.json").write_text(json.dumps(logs, indent=1) + "\n", encoding="utf-8", newline="\n")

people = ["a.brandt", "c.ferreira", "d.novak", "h.sato", "k.adeyemi", "l.moreau", "n.haddad", "p.lindqvist", "r.castillo", "t.nakai"]
version = {"checkout": [4, 2, 0], "search": [3, 5, 0], "accounts": [7, 1, 0], "billing": [2, 8, 0], "gateway": [5, 0, 0]}
lines = []
for n in range(440):
    service = rng.choice(list(version))
    v = version[service]
    if rng.random() < 0.6:
        v[1], v[2] = v[1] + 1, 0
    else:
        v[2] += 1
    day = 1 + n * 340 // 440
    month, dom = 1 + (day - 1) // 31, 1 + (day - 1) % 28
    lines.append(f"2026-{month:02}-{dom:02} {rng.randint(8, 18):02}:{rng.randint(0, 59):02} {service} {'.'.join(map(str, v))} deployed by {rng.choice(people)}")
lines.sort()
(data / "deployments.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
