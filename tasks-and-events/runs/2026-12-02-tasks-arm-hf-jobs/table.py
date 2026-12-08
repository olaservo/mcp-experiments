"""Print one line per finished run: python table.py [GLOB]"""
import glob, json, sys
for f in sorted(glob.glob(f"runs/{sys.argv[1] if len(sys.argv) > 1 else '*'}/summary.json")):
    s = json.load(open(f, encoding="utf-8"))
    c = s["counters"]
    print(s["label"].ljust(28), s["scenario"].ljust(7), ("ok" if s["answered_correctly"] else "WRONG").ljust(5),
          "ep", str(s["epochs_run"]).rjust(2), "div", str(s["diverged_at_epoch"]).rjust(4), "tok", str(s["total_tokens"]).rjust(7),
          "calls", str(s["model_calls"]).rjust(2), "turns", s["turns"], "get", str(c.get("tasks/get (background)", 0)).rjust(3),
          "epoll", str(c.get("events/poll", 0)).rjust(2), "fu", int(s["follow_up_asked"]), "other", s["other_jobs_started"],
          "tools", ",".join(f"{k}={v}" for k, v in s["tool_calls"].items()))
