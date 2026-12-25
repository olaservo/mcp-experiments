"""What one trial cost and where it first saw each fact, from its history.json.

A fact has a pattern in the task's meta.json, and `also` for the same fact in other words. It is seen at the first tool result that
matches either. The page is the file of Blood's repository that holds the matched text, and a match that no file holds is a compiler's
message. A match in a file the agent wrote does not count.
"""

import json
import re
from functools import cache
from pathlib import Path

RUNS = re.compile(r"\bblood\s+(?:check|test|run|build|lint)\b")


def channel(message: dict, name: str) -> dict:
    parts = (message.get("channels") or {}).get(name) or []
    return json.loads(parts[0]["text"]) if parts else {}


def plain(text: str) -> str:
    """A shell result is printed as a Python value, with its line breaks and quotes escaped."""
    return text.replace("\\n", "\n").replace("\\t", "\t").replace("\\'", "'").replace('\\"', '"').replace("\\\\", "\\")


def kind_of(path: str) -> str:
    name = path.rsplit("/", 1)[-1]
    if path.endswith(".sig"):
        return "signatures"
    if path.startswith("docs/guide") or path.startswith("skills/") or "/references/" in path :
        return "guide"
    if name in ("README.md", "SKILL.md"):
        return "package list" if path in ("pkg/README.md", "README.md") else "readme"
    if path.endswith(".blood"):
        return "test" if re.search(r"tests?\b|_test", path) else "source"
    return "other"


@cache
def pages(source: Path, pattern: str) -> dict[str, str]:
    """The files of the repository that state a fact, with their text on one line."""
    return {p: flat(t) for p, t in everything(source).items() if re.search(pattern, t)}


@cache
def everything(source: Path) -> dict[str, str]:
    files = (p for p in source.rglob("*") if p.suffix in (".md", ".sig", ".blood") and p.is_file())
    return {p.relative_to(source).as_posix(): p.read_text(encoding="utf-8", errors="replace") for p in files}


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def page_of(source: Path, pattern: str, text: str, m: re.Match, said: str) -> str | None:
    """The page a match was printed from: the one that shares the most text around it, then one the calls name."""
    held = {p: t for p, t in pages(source, pattern).items() if flat(m[0]).strip() in t}
    for around in (200, 100, 50, 25, 10):
        near = flat(text[max(0, m.start() - around) : m.end() + around]).strip()
        if hits := {p: t for p, t in held.items() if near in t}:
            held = hits
            break
    named = [p for p in held if p in said or p.split("/")[-2:][0] in said]
    return next(iter(named or held), None)


def place_of(calls: list[dict], version: str, cloned: bool, page: str) -> str:
    """Where a page was read. Only `both` has two places: the server, if a call to it is in the script, or else the clone."""
    if version == "both":
        asked = any(c["tool"] in ("read_mcp_skill", "get_resource", "get_group") for c in calls)
        return "server" if asked or not cloned else "repo"
    return {"files": "files", "repo": "repo", "skills": "server", "groups": "server"}.get(version, "own")


def read(history: dict, surface: dict, facts: list[dict], version: str, source: Path) -> dict:
    facts = [f | {"pattern": f["pattern"] + ("|" + f["also"] if f.get("also") else "")} for f in facts]
    start = plain(json.dumps(surface))
    seen = {f["id"]: {"where": "start", "kind": "listing", "call": 0, "tokens": 0, "seconds": 0.0} for f in facts if re.search(f["pattern"], start)}
    new = cached = out = reasoning = calls = tools = 0
    model_ms = tool_ms = run_ms = wait_ms = 0.0
    cost, cloned, written = 0.0, False, ""
    for message in history["messages"]:
        if message["role"] == "assistant":
            for a in channel(message, "fast-agent-usage").get("provider_attempts", []):
                p, c = a["prompt"], a["completion"]
                hit = p.get("cache_read") or 0
                new, cached, out, reasoning = new + (p["total"] or 0) - hit, cached + hit, out + (c["total"] or 0), reasoning + (c.get("reasoning") or 0)
                cost += a.get("cost_usd") or 0
            # Waiting to ask again after the provider refused is not the model's time.
            wait = 1000 * sum(r.get("wait_seconds") or 0 for r in channel(message, "fast-agent-retry").get("retries", []))
            model_ms += channel(message, "fast-agent-timing").get("duration_ms", 0) - wait
            wait_ms += wait
            calls += 1
            for call in (message.get("tool_calls") or {}).values():
                written += plain(json.dumps((call.get("params") or call).get("arguments")))
        tool_ms += sum(t["timing_ms"] or 0 for t in channel(message, "fast-agent-tool-timing").values())
        for result in (message.get("tool_results") or {}).values():
            inner = (result.get("_meta") or {}).get("fast-agent-ptc-calls") or []
            tools += len(inner)
            run_ms += sum(c.get("timing_ms") or 0 for c in inner if RUNS.search(json.dumps(c.get("arguments"))))
            cloned = cloned or any("git clone" in json.dumps(c.get("arguments")) for c in inner)
            text = plain("\n".join(c.get("text") or "" for c in result["content"]))
            for f in facts:
                if f["id"] in seen:
                    continue
                # Text the agent wrote itself and then printed is not where it learned it.
                for m in re.finditer(f["pattern"], text):
                    line = text[text.rfind("\n", 0, m.start()) + 1 : (text.find("\n", m.end()) + 1 or len(text) + 1) - 1].strip()
                    if len(line) > 8 and line in written:
                        continue
                    page = page_of(source, f["pattern"], text, m, json.dumps([c.get("arguments") for c in inner]))
                    where, kind = (place_of(inner, version, cloned, page), kind_of(page)) if page else ("compiler", "error")
                    seen[f["id"]] = {"where": where, "kind": kind, "call": calls, "tokens": new + cached + out, "seconds": round((model_ms + tool_ms) / 1000, 1)}
                    break
    return {
        "new": new, "cached": cached, "output": out, "reasoning": reasoning, "cost": round(cost, 6), "calls": calls, "tools": tools,
        "model_seconds": round(model_ms / 1000, 1), "tool_seconds": round(tool_ms / 1000, 1), "blood_seconds": round(run_ms / 1000, 1), "wait_seconds": round(wait_ms / 1000, 1),
        "facts": {f["id"]: seen.get(f["id"], {"where": "never", "kind": ""}) for f in facts},
    }
