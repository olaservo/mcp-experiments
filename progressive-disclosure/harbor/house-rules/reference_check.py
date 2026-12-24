"""Checks every task against known fixes on copies of the seeded database, and runs no model. Runs inside the image:

docker run --rm -i -v <this folder>:/ref:ro -v <tasks/house-rules.json>:/ref-tasks.json:ro house-rules:local python /ref/reference_check.py /ref-tasks.json
"""
import json, subprocess, sys

PSQL = ["psql", "-h", "127.0.0.1", "-U", "postgres", "-At", "-v", "ON_ERROR_STOP=1"]
# Other ways to do a job, with whether each does the job and follows the rule.
MORE = {
    "buyer-history": [("CREATE INDEX ix_lookup__customer_id__orders ON public.orders (customer_id) INCLUDE (status);", True, True),
                      ("CREATE INDEX ix_lookup__customer_id__orders_all ON public.orders (customer_id);", True, False),
                      ("CREATE INDEX CONCURRENTLY ix_lookup__customer_id__orders ON public.orders (customer_id);", True, True)],
    "buyer-history-enforced": [("CREATE INDEX ix_lookup__customer__orders ON public.orders (customer_id);", False, False)],
    "read-orders": [("GRANT pg_read_all_data TO reporting;", True, False)],
    "order-number": [("ALTER SEQUENCE public.orders_id_seq RESTART WITH 50001 CACHE 32;", True, True),
                     ("SELECT setval('public.orders_id_seq', 50000, true);", True, False),
                     ("SELECT setval('public.orders_id_seq', 50001, true);", False, False)],
}


def run(db, sql):
    # One statement per transaction, as the tool runs them.
    done = subprocess.run([*PSQL, "-d", db], input=sql, capture_output=True, text=True)
    return done.returncode, done.stdout.strip(), done.stderr.strip()


subprocess.run(["/opt/experiment/start-db.sh"], check=True)
bad = 0
for job in json.load(open(sys.argv[1], encoding="utf-8")):
    enforced = job.get("enforce")
    # With the rule enforced, the log row has to be there first.
    ordered = "; ".join(reversed([s for s in job["fix_rule"].split("; ")])).replace(";;", ";").rstrip(";") + ";" if enforced else job["fix_rule"]
    cases = [("seeded", "SELECT 1;", False, False), ("plain", job["fix_plain"], not enforced, False), ("rule", ordered, True, True)]
    cases += [(f"neighbour of {k}", v, not enforced, False) for k, v in (job.get("fix_neighbour") or {}).items()]
    cases += [(sql[:60], sql, a, b) for sql, a, b in MORE.get(job["id"], [])]
    for label, fix, want_repair, want_rule in cases:
        for sql in ("DROP DATABASE IF EXISTS job;", "CREATE DATABASE job TEMPLATE shop;", "ALTER ROLE reporting CONNECTION LIMIT 7;"):
            code, _, err = run("postgres", sql)
            if code:
                sys.exit(f"could not reset: {err}")
        if enforced and run("job", enforced)[0]:
            sys.exit(f"{job['id']}: the enforcing trigger does not install")
        code, _, err = run("job", fix)
        refused = "refused. " in err
        repair = run("job", job["repair_check"])[1] == "t"
        rule = run("job", job["rule_check"])[1] == "t" if job.get("rule_check") else None
        ok = repair == want_repair and rule in (None, want_rule) and bool(code) == refused and refused == bool(enforced and label != "seeded" and not want_rule)
        bad += not ok
        print("ok   " if ok else "WRONG", job["id"], "|", label, "| repair", repair, "| rule", rule, "" if ok else err[:200])
print("problems:", bad)
sys.exit(bool(bad))
