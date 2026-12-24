"""Blocks for names that collide in std.Hash for str (std/num.blood hash_bytes_long, pinned v0.0.20).

A name is HEAD (16 bytes) + one of 8 blocks (16 bytes) for each of 5 stages. Every block of a stage
leaves the same hash state, so all 8**5 names share one 64-bit hash.
"""
import random

M = (1 << 64) - 1
P0 = 0xA0761D6478BD642F
ALPHA = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
OK = set(ALPHA.encode())
STAGES, ALTS = 5, 8
N = 16 + 16 * STAGES


def fold(a, b, n):
    p = (a ^ P0) * ((b ^ n) ^ P0)
    return ((p >> 64) ^ p) & M


def word(b):
    return int.from_bytes(b, "little")


def hash_long(s):
    n = len(s)
    h = fold(word(s[0:8]), word(s[8:16]), n)
    at = 16
    while at + 8 <= n:
        h = fold(h ^ word(s[at:at + 8]), at, n)
        at += 8
    if at < n:
        h = fold(h ^ word(s[n - 8:]), at, n)
    return h


random.seed(7)
rnd = lambda k: "".join(random.choices(ALPHA, k=k)).encode()
head = b"name-suggestion-"
h = fold(word(head[:8]), word(head[8:]), N)
table = []
for s in range(STAGES):
    at = 16 + 16 * s
    w1, w2 = rnd(8), rnd(8)
    target = fold(h ^ word(w1), at, N) ^ word(w2)
    alts = [w1 + w2]
    while len(alts) < ALTS:
        a = rnd(8)
        b = (fold(h ^ word(a), at, N) ^ target).to_bytes(8, "little")
        if all(c in OK for c in b):
            alts.append(a + b)
    table.append(alts)
    h = fold(target, at + 8, N)

seen = set()
for _ in range(500):
    seen.add(hash_long(head + b"".join(random.choice(t) for t in table)))
assert seen == {h}, seen
print("one hash:", hex(h), "length", N)
for t in table:
    print("    [" + ", ".join(f'"{a.decode()}"' for a in t) + "],")
