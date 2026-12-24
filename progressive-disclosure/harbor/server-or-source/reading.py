"""What one trial cost and where it first saw each fact, from its history.json.

A fact is a pattern from the task's meta.json. It is seen at the first tool result that matches it, and the source is read from
the calls of that script. A match in the output of the agent's own program, or in a file it wrote, does not count as a source.
"""

import json
import re

PAGE = re.compile(r"(?:blood-docs/|docs://blood/|skill://)([\w./-]+)|((?:pkg|docs|std|skills|compiler|examples|apps|tools|bench)/[\w./-]+)")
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
    if path.startswith("docs/guide") or path.startswith("skills/") or "/references/" in path or path.startswith(("blood/", "guide-")):
        return "guide"
    if name in ("README.md", "SKILL.md"):
        return "package list" if path in ("pkg/README.md", "README.md") else "readme"
    if path.endswith(".blood"):
        return "test" if re.search(r"tests?\b|_test", path) else "source"
    return "other"


def source_of(calls: list[dict], cloned: bool, text: str, at: int) -> tuple[str, str]:
    """(where, kind) of a result: server, files, repo, compiler or own, and which sort of page."""
    paths, where = [], None
    for call in calls:
        said = json.dumps(call.get("arguments") or {})
        if call["tool"] in ("read_mcp_skill", "get_resource"):
            where = "server"
            args = call["arguments"]
            paths.append(PAGE.sub(lambda m: m[1] or m[2], str(args.get("uri", ""))) if not args.get("path") else str(args["path"]))
        elif call["tool"] in ("get_group", "list_resources", "search_tools"):
            where = where or "server"
            paths.append("listing")
        elif call["tool"] == "shell":
            found = [m[1] or m[2] for m in PAGE.finditer(said)]
            if "blood-docs" in said:
                where = where or "files"
            elif cloned and (found or re.search(r"\b(cat|sed|grep|rg|head|ls|find)\b", said)) and not (RUNS.search(said) and not found):
                where = where or "repo"
            elif RUNS.search(said):
                where = where or "compiler"
            paths += found
    if where in (None, "compiler"):
        return where or "own", "error" if where else "output"
    # With several pages in one script, the last path printed before the match, as grep and headings print it, or the first page.
    before = [m[1] or m[2] for m in PAGE.finditer(text[:at])]
    path = before[-1] if before else paths[0] if paths else ""
    return where, "listing" if path == "listing" else kind_of(path)


def read(history: dict, surface: dict, facts: list[dict]) -> dict:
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
                    where, kind = source_of(inner, cloned, text, m.start())
                    seen[f["id"]] = {"where": where, "kind": kind, "call": calls, "tokens": new + cached + out, "seconds": round((model_ms + tool_ms) / 1000, 1)}
                    break
    return {
        "new": new, "cached": cached, "output": out, "reasoning": reasoning, "cost": round(cost, 6), "calls": calls, "tools": tools,
        "model_seconds": round(model_ms / 1000, 1), "tool_seconds": round(tool_ms / 1000, 1), "blood_seconds": round(run_ms / 1000, 1), "wait_seconds": round(wait_ms / 1000, 1),
        "facts": {f["id"]: seen.get(f["id"], {"where": "never", "kind": ""}) for f in facts},
    }
