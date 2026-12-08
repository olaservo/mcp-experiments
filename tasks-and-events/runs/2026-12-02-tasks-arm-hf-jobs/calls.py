"""Print a run's tool calls and results in order: python calls.py LABEL"""
import json, sys
d = json.load(open(f"runs/{sys.argv[1]}/history.json", encoding="utf-8"))
for m in d["messages"]:
    for c in (m.get("tool_calls") or {}).values():
        p = c.get("params", {}); print("CALL  ", p.get("name"), json.dumps(p.get("arguments"))[:160])
    for r in (m.get("tool_results") or {}).values():
        t = " ".join(x.get("text", "") for x in r.get("content", []) if isinstance(x, dict))
        print("RESULT", t[:220].replace("\n", " | "))
    if m.get("role") == "user":
        t = " ".join(x.get("text", "") for x in m.get("content", []) if isinstance(x, dict))
        if t and not t.startswith("Start a Hugging"): print("USER  ", t[:220].replace("\n", " | "))
    if m.get("role") == "assistant":
        t = " ".join(x.get("text", "") for x in m.get("content", []) if isinstance(x, dict))
        if t: print("ASSIST", t[:160].replace("\n", " "))
