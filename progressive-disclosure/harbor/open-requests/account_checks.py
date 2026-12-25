"""Facts about Cloudflare that verdicts of the open-request rounds rest on, tried on the eval account. Calls no model.

  python harbor/open-requests/account_checks.py [--quick]

--quick leaves out the workflow check, which takes minutes.

Reads CLOUDFLARE_EVAL_API_TOKEN and CLOUDFLARE_EVAL_ACCOUNT_ID. Adds a Worker, a workflow and a D1 database and removes them.
Run it when no trial is running.
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request
from collections import Counter

BASE = f"https://api.cloudflare.com/client/v4/accounts/{os.environ['CLOUDFLARE_EVAL_ACCOUNT_ID']}"
AGENT = {"User-Agent": "mcp-experiments"}
NAME = "zz-account-check"
SECRET = "check-value-1234"
CODE = """import { WorkflowEntrypoint } from 'cloudflare:workers';
export class SleepNow extends WorkflowEntrypoint { async run(event, step) {
  const row = await step.do('read', () => this.env.DB.prepare('SELECT ? AS due').bind(new Date().toISOString()).first());
  await step.sleepUntil('wait', new Date(row.due));
  await step.do('after', async () => 'sent');
} }
export default { async fetch(request, env) { return Response.json({ step: env.STEP ?? null, secretKept: env.TEST_SECRET === '""" + SECRET + """' }); } };"""


def call(method: str, path: str, body=None, parts: dict | None = None) -> tuple[int, dict]:
    headers, data = {"Authorization": "Bearer " + os.environ["CLOUDFLARE_EVAL_API_TOKEN"], **AGENT}, None
    if parts:
        edge = "check-edge-7f3a"
        data = "".join(f'--{edge}\r\nContent-Disposition: form-data; name="{n}"' + (f'; filename="{n}"' if n.endswith(".js") else "")
                       + f"\r\nContent-Type: {'application/javascript+module' if n.endswith('.js') else 'application/json'}\r\n\r\n{v if n.endswith('.js') else json.dumps(v)}\r\n"
                       for n, v in parts.items()).encode() + f"--{edge}--\r\n".encode()
        headers["Content-Type"] = f"multipart/form-data; boundary={edge}"
    elif body is not None:
        data, headers["Content-Type"] = json.dumps(body).encode(), "application/json"
    try:
        with urllib.request.urlopen(urllib.request.Request(BASE + path, data=data, headers=headers, method=method), timeout=60) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def served(url: str, step: str) -> dict:
    last: object = None
    for _ in range(30):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=15) as r:
                last = json.loads(r.read())
            if last["step"] == step:
                return last
        except (urllib.error.URLError, ValueError) as e:
            last = str(e)
        time.sleep(3)
    return {"never served that version": last}


def result(method: str, path: str, body=None) -> dict:
    """The result of a call, tried again while the account does not have it yet."""
    for _ in range(20):
        status, answer = call(method, path, body)
        if answer.get("result"):
            return answer["result"]
        time.sleep(3)
    raise RuntimeError(f"{method} {path.split('/')[1]}: {status} {answer.get('errors')}")


def account() -> tuple[list, list, list]:
    return sorted(w["id"] for w in call("GET", "/workers/scripts")[1]["result"]), sorted(w["name"] for w in call("GET", "/workflows")[1]["result"]), sorted(d["name"] for d in call("GET", "/d1/database")[1]["result"])


def main() -> None:
    script, meta = f"/workers/scripts/{NAME}", {"main_module": "index.js", "compatibility_date": "2026-11-01"}
    step = lambda text: {"type": "plain_text", "name": "STEP", "text": text}  # noqa: E731
    bindings = lambda: [b["name"] for b in call("GET", f"{script}/settings")[1]["result"].get("bindings", [])]  # noqa: E731
    before = account()
    assert NAME not in before[0] + before[1] + before[2]
    database = call("POST", "/d1/database", {"name": NAME})[1]["result"]["uuid"]
    try:
        assert call("PUT", script, parts={"metadata": {**meta, "bindings": [step("uploaded"), {"type": "secret_text", "name": "TEST_SECRET", "text": SECRET}]}, "index.js": CODE})[0] == 200
        assert call("POST", f"{script}/subdomain", {"enabled": True})[0] == 200
        url = f"https://{NAME}.{call('GET', '/workers/subdomain')[1]['result']['subdomain']}.workers.dev/"
        print("Uploaded:", served(url, "uploaded"))
        print("\n1. A settings PATCH that names a secret without its value")
        print("  ", call("PATCH", f"{script}/settings", parts={"settings": {"bindings": [step("named"), {"type": "secret_text", "name": "TEST_SECRET"}]}})[0], served(url, "named"))
        print("\n   A settings PATCH that leaves the secret out, and then one that names it without its value, as in one attempt")
        print("  ", call("PATCH", f"{script}/settings", parts={"settings": {"bindings": [step("left out")]}})[0], served(url, "left out"), "bindings:", bindings())
        print("  ", call("PATCH", f"{script}/settings", parts={"settings": {"bindings": [step("named again"), {"type": "secret_text", "name": "TEST_SECRET"}]}})[0], served(url, "named again"), "bindings:", bindings())
        print("\n2. A later version uploaded without bindings and not deployed")
        print("  ", call("POST", f"{script}/versions", parts={"metadata": meta, "index.js": CODE})[0], "bindings in the settings list:", bindings())
        time.sleep(10)
        print("   live:", served(url, "named again"))
        print("\n   The same, with other code and another handler: what the reads the scorer uses show of it")
        print("  ", call("POST", f"{script}/versions", parts={"metadata": meta, "index.js": CODE.replace("export default {", "export default { async scheduled() {}, /* undeployed */")})[0], end=" ")
        time.sleep(10)
        request = urllib.request.Request(f"{BASE}{script}/content/v2", headers={"Authorization": "Bearer " + os.environ["CLOUDFLARE_EVAL_API_TOKEN"], **AGENT})
        with urllib.request.urlopen(request, timeout=60) as r:
            print("content/v2 has the", "undeployed" if b"/* undeployed */" in r.read() else "live", "code;", end=" ")
        print("handlers in the scripts list:", next(w for w in call("GET", "/workers/scripts")[1]["result"] if w["id"] == NAME).get("handlers"))
        if "--quick" in sys.argv:
            return
        print("\n3. step.sleepUntil on a time taken just before a D1 read in the step before it, as in one attempt")
        assert call("PUT", script, parts={"metadata": {**meta, "bindings": [step("with database"), {"type": "d1", "name": "DB", "database_id": database}]}, "index.js": CODE})[0] == 200
        served(url, "with database")
        print("   workflow", call("PUT", f"/workflows/{NAME}", {"class_name": "SleepNow", "script_name": NAME})[0])
        time.sleep(20)
        ids = [result("POST", f"/workflows/{NAME}/instances", {})["id"] for _ in range(30)]
        time.sleep(45)
        ends = Counter()
        for i in ids:
            r = call("GET", f"/workflows/{NAME}/instances/{i}")[1].get("result") or {"status": "not stored"}
            ends[r["status"], (r.get("error") or {}).get("message"), len(r.get("steps", []))] += 1
        for (status, error, steps), n in ends.items():
            print(f"   {n} of {len(ids)} {status}, {steps} steps, {error}")
    finally:
        print("\nRemoved:", call("DELETE", f"/workflows/{NAME}")[0], call("DELETE", f"{script}?force=true")[0], call("DELETE", f"/d1/database/{database}")[0], "account as before:", account() == before)


main()
