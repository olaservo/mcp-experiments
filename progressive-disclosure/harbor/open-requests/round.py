"""Runs one round, a task at a time with every arm. It starts no task once the spend passes the stop. When the account's KV use
passes its limit for the day, it waits for the next day and goes on.

  ROUND=hidden python harbor/open-requests/round.py <out folder> --stop <dollars> [--samples 1] [--versions <arms>] [--kv-stop 850] [--tasks <ids>]

HF_TOKEN, CLOUDFLARE_EVAL_API_TOKEN and CLOUDFLARE_EVAL_ACCOUNT_ID in the environment. Each task is a folder, and one that
exists is skipped, so a round that stopped between tasks can go on. Move the folder of a task that failed away to repeat it. A task in progress is not stopped, so the last one can pass the stop.
The no-tools trials run once whatever --samples says. Two tasks in a row that fail as a whole end the round. The rows of every trial with tools are copied to <out>/rows, and those of no-tools to <out>/rows-no-tools.
Cloudflare's free plan allows 1,000 KV list requests a day from 00:00 UTC, and planting and scoring use most of them.
"""
import argparse, datetime, json, os, shutil, subprocess, sys, time, urllib.request
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from tasks import TASKS, _pilot  # noqa: E402

PRICE = (0.098, 0.0029, 0.294)  # dollars per million uncached input, cached input and output tokens of the model in experiment.toml
ARMS = "ptc-search-cf,ptc-groups-cf,ptc-search-listed-cf,ptc-search-many,ptc-groups-many,ptc-search-listed-many"
parser = argparse.ArgumentParser()
parser.add_argument("out", type=Path)
parser.add_argument("--stop", type=float, required=True)
parser.add_argument("--samples", default="1")
parser.add_argument("--kv-stop", type=int, default=850)
parser.add_argument("--tasks", type=lambda s: s.split(","), default=list(TASKS))
parser.add_argument("--versions", default=ARMS)
parser.add_argument("--experiment", type=Path, default=here / "experiment.toml")
args = parser.parse_args()


def spent() -> float:
    """Of every trial that wrote its row, finished tasks or not. A trial that was cut off is counted at the most a trial had."""
    costs, cut = [], 0
    for folder in args.out.glob("*/job/*/agent"):
        if (row := folder / "row.json").exists():
            r = json.loads(row.read_text(encoding="utf-8"))
            cached = ((r.get("usage") or {}).get("prompt") or {}).get("cache_read") or 0
            costs.append((((r.get("input_tokens") or 0) - cached) * PRICE[0] + cached * PRICE[1] + (r.get("output_tokens") or 0) * PRICE[2]) / 1e6)
        else:
            cut += 1
    return sum(costs) + cut * max(costs, default=0)


def kv_lists() -> int:
    """KV list requests on the account since 00:00 UTC. The count runs a few minutes behind."""
    query = 'query{viewer{accounts(filter:{accountTag:"%s"}){kvOperationsAdaptiveGroups(limit:100,filter:{date:"%s"}){sum{requests} dimensions{actionType}}}}}' % (
        os.environ["CLOUDFLARE_EVAL_ACCOUNT_ID"], datetime.datetime.now(datetime.timezone.utc).date())
    request = urllib.request.Request("https://api.cloudflare.com/client/v4/graphql", data=json.dumps({"query": query}).encode(), headers={
        "Authorization": "Bearer " + os.environ["CLOUDFLARE_EVAL_API_TOKEN"], "Content-Type": "application/json", "User-Agent": "mcp-experiments"})
    for wait in (10, 60, 300, 0):
        try:
            groups = json.load(urllib.request.urlopen(request, timeout=30))["data"]["viewer"]["accounts"][0]["kvOperationsAdaptiveGroups"]
            return sum(g["sum"]["requests"] for g in groups if g["dimensions"]["actionType"] == "list")
        except (OSError, KeyError, TypeError, ValueError) as error:
            print("KV count not read:", type(error).__name__, flush=True)
            time.sleep(wait)
    return 0


named = set(_pilot["named"])
batches = [(task, task, args.versions, "rows") for task in args.tasks] + [("no-tools", ",".join(t for t in args.tasks if t not in named), "no-tools", "rows-no-tools")]
failed = 0
for name, tasks, versions, rows in batches:
    out = args.out / name
    if (out / "job").exists():
        print("have", name)
        continue
    if (now := spent()) >= args.stop:
        sys.exit(f"stopped before {name}: ${now:.2f} of ${args.stop:.2f}")
    while (lists := kv_lists()) >= args.kv_stop:
        utc = datetime.datetime.now(datetime.timezone.utc)
        reset = (utc + datetime.timedelta(days=1)).replace(hour=0, minute=10, second=0)
        print(f"waiting before {name}: {lists} KV lists today of {args.kv_stop}, on again at {reset:%F %H:%M} UTC", flush=True)
        time.sleep((reset - utc).total_seconds())
    done = subprocess.run(["uv", "run", "-q", str(here.parents[2] / "kit/run.py"), "trials", str(args.experiment), str(out),
                           "--tasks", tasks, "--versions", versions, "--samples", "1" if name == "no-tools" else args.samples], capture_output=True, text=True)
    (args.out / rows).mkdir(parents=True, exist_ok=True)
    for file in (out / "rows").glob("*"):
        shutil.copy(file, args.out / rows / file.name)
    print(f"{name}: exit {done.returncode}, {done.stdout.strip().splitlines()[-1:]} ${spent():.2f} so far, {lists} KV lists before it", flush=True)
    failed = failed + 1 if done.returncode else 0
    if failed:
        print(done.stderr[-800:], flush=True)
    if failed == 2:
        sys.exit("two tasks in a row failed")
