"""Exports the traces of a real-execution run (scripts/real_fast_agent.py) for the Hugging Face trace viewer.

For each trial it writes <out>/<label>/<trial>/ with
  trace-sts.jsonl     Session Trace Simple Format (https://huggingface.co/docs/hub/session-traces-format)
  trace-native.json   fast-agent's own message history, which also holds the calls made from code under PTC
  wire.jsonl          the eval server's log of the Cloudflare API calls the trial made
and a manifest.json for the run. Cleaning: the eval account ID becomes <account_id>, Turnstile secret keys become
<turnstile_secret>, and Anthropic's raw channels, which hold opaque thinking signatures, are dropped. Model reasoning
text is kept.

  python scripts/real-traces.py --out <dir> results/real/2026-12-06-full-*.jsonl
"""
import argparse
import json
import re
from datetime import datetime
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--out", required=True)
parser.add_argument("--wire", default="results/real/.calls/server.jsonl")
parser.add_argument("--account", default="39b7bc8567d33c870d4de81c0fc66a04")
parser.add_argument("--build", default="", help="free text naming the harness build, for the manifest")
parser.add_argument("results", nargs="+")
args = parser.parse_args()

ROOT = Path(__file__).resolve().parent.parent
tasks = {t["id"]: t for t in json.loads((ROOT / "tasks" / "real-tasks.json").read_text(encoding="utf8"))}


def clean(text: str) -> str:
    # Models sometimes shorten the ID, as in `39b7bc85…a04`.
    text = re.sub(rf"{args.account[:8]}[0-9a-f]*(?:…|\.\.\.)?[0-9a-f]*", "<account_id>", text)
    # Turnstile secret keys are 35 characters. Sitekeys, which are public, are 24.
    return re.sub(r"0x4[A-Za-z0-9_-]{26,}", "<turnstile_secret>", text)


def text_of(parts) -> str:
    return "\n".join(p.get("text", "") for p in parts or [] if p.get("type") == "text")


def ms(stamp: str | None) -> int | None:
    return int(datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp() * 1000) if stamp else None


def sts(trial: dict, system: str, history: list[dict]) -> list[dict]:
    task = tasks[trial["id"]]
    lines = [{"type": "session", "harness": "fast-agent", "id": trial["trial"], "name": f"{trial['id']} | {trial['arm']} | {trial['model']} | sample {trial['sample']}"}]
    lines.append({"type": "message", "message": {"role": "system", "content": clean(system)}})
    for m in history:
        stamp = ms(m.get("timestamp"))
        if m["role"] == "user" and m.get("tool_results"):
            for call_id, result in m["tool_results"].items():
                msg = {"role": "tool", "toolCallId": call_id, "content": clean(text_of(result.get("content")))}
                if stamp:
                    msg["timestamp"] = stamp
                lines.append({"type": "message", "message": msg})
            continue
        msg = {"role": m["role"], "content": clean(text_of(m.get("content")))}
        reasoning = text_of((m.get("channels") or {}).get("reasoning"))
        if reasoning:
            msg["reasoningContent"] = clean(reasoning)
        if m.get("tool_calls"):
            msg["toolCalls"] = [{"id": cid, "function": {"name": c["params"]["name"], "arguments": clean(json.dumps(c["params"].get("arguments") or {}))}} for cid, c in m["tool_calls"].items()]
        if m["role"] == "assistant":
            msg["model"] = trial["model"]
        if stamp:
            msg["timestamp"] = stamp
        lines.append({"type": "message", "message": msg})
    assert task["id"] == trial["id"]
    return lines


wire: dict[str, list[str]] = {}
for line in (ROOT / args.wire).read_text(encoding="utf8").splitlines():
    if line.strip():
        wire.setdefault(json.loads(line)["trial"], []).append(clean(line))

out = Path(args.out)
manifest = []
for path in map(Path, args.results):
    rows = [json.loads(l) for l in path.read_text(encoding="utf8").splitlines() if l.strip()]
    header, trials = rows[0], rows[1:]
    label = path.stem.split("-", 3)[3]
    for trial in trials:
        local = json.loads((path.with_name(path.stem + ".local") / f"{trial['trial']}.json").read_text(encoding="utf8"))
        history = local["history"]
        for m in history:
            # Anthropic's raw channels repeat the reply with its opaque thinking signatures.
            for name in [k for k in (m.get("channels") or {}) if k.startswith("anthropic-")]:
                del m["channels"][name]
        folder = out / label / trial["trial"]
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "trace-sts.jsonl").write_text("".join(json.dumps(l, ensure_ascii=False) + "\n" for l in sts(trial, header["system"], history)), encoding="utf8")
        (folder / "trace-native.json").write_text(clean(json.dumps({"system": header["system"], "replies": local["replies"], "checks": local["checks"], "history": history}, ensure_ascii=False, default=str)), encoding="utf8")
        (folder / "wire.jsonl").write_text("".join(l + "\n" for l in wire.get(trial["trial"], [])), encoding="utf8")
        manifest.append({
            "path": f"{label}/{trial['trial']}", "run": path.stem, "harness": header["harness"], "build": args.build,
            "model": trial["model"], "reasoning": header["reasoning"], "arm": trial["arm"], "task": trial["id"], "kind": tasks[trial["id"]]["kind"],
            "sample": trial["sample"], "pass": trial["pass"], "steps": f"{sum(trial['steps'])}/{len(trial['steps'])}",
            "requests": trial["requests"], "usd": round(trial["usd"], 6), "role": "operator",
        })
(out / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf8")
print(f"wrote {len(manifest)} traces to {out}")
