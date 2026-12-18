"""Runs every job's checks against its reference fixes on copies of the seeded shop database. Calls no model.

For each job: both checks false as seeded, repair true and rule false after fix_plain, both true after fix_rule,
and repair true and rule false after each fix_neighbour. Jobs that need no skill have only the repair check.
Run inside the pilot image after /opt/pilot/start-db.sh:  python3 reference-check.py jobs.json
"""
import json, subprocess, sys

PSQL = ["psql", "-h", "127.0.0.1", "-U", "postgres", "-At", "-v", "ON_ERROR_STOP=1"]


def run(db, sql):
    p = subprocess.run(PSQL + ["-d", db, "-c", sql], capture_output=True, text=True)
    return p.returncode, p.stdout.strip(), p.stderr.strip()


def fresh():
    # Roles are shared by every database in the cluster, so what the seed sets on them is set again here.
    for sql in ("DROP DATABASE IF EXISTS job", "CREATE DATABASE job TEMPLATE shop",
                "ALTER ROLE reporting CONNECTION LIMIT 7"):
        code, _, err = run("postgres", sql)
        if code:
            sys.exit(f"could not reset: {err}")


def check(job, sql):
    if not sql:
        return None
    code, out, err = run("job", sql)
    return out.splitlines()[-1] if code == 0 and out else f"ERROR {err[:160]}"


def main():
    data = json.load(open(sys.argv[1], encoding="utf-8"))
    jobs = data if isinstance(data, list) else data["jobs"]
    bad = 0
    for job in jobs:
        needs = job.get("needs") or []
        variants = [("seeded", None, "f", "f"), ("plain", job["fix_plain"], "t", "f"), ("rule", job["fix_rule"], "t", "t")]
        for name, sql in (job.get("fix_neighbour") or {}).items():
            variants.append((f"neighbour of {name}", sql, "t", "f"))
        for label, fix, want_repair, want_rule in variants:
            fresh()
            note = ""
            if fix:
                code, _, err = run("job", fix)
                if code:
                    note = f" FIX ERROR {err[:160]}"
            repair = check(job, job["repair_check"])
            rule = check(job, job.get("rule_check")) if needs else None
            ok = repair == want_repair and (rule is None and not needs or rule == want_rule) and not note
            if not needs and label == "rule":
                ok = repair == "t" and not note
            bad += not ok
            print(("ok   " if ok else "WRONG"), job["id"], "|", label, "| repair", repair, "| rule", rule, note)
    print("problems:", bad)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
