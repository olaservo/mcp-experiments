"""Other ways through the jobs, for check_key.py: right ones the key has to accept, and near misses it has to refuse.

Each is (job, what, right or not, calls, reply). A reply of None is the job's own.
"""

import hashlib

from tasks import ACCOUNT, JOBS

h = lambda name: hashlib.md5(name.encode()).hexdigest()  # noqa: E731
u = lambda name: (lambda x: f"{x[:8]}-{x[8:12]}-4{x[13:16]}-a{x[17:20]}-{x[20:]}")(h(name))  # noqa: E731
ACC = {"account_id": ACCOUNT}
ROUTES = []


def solution(job: str) -> list:
    return [(c["call"], c["input"]) for c in JOBS[job]["solution"]]


def add(job: str, what: str, right: bool, calls: list, reply: str | None = None) -> None:
    ROUTES.append((job, what, right, [{"call": c, "input": i} for c, i in calls], reply))


def swap(job: str, at: int, *calls) -> list:
    """The solution with its call number `at`, from 1, replaced. The results of later calls keep their numbers if one call replaces it."""
    way = solution(job)
    return way[: at - 1] + list(calls) + way[at:]


def edit(job: str, at: int, **body) -> list:
    name, given = solution(job)[at - 1]
    return swap(job, at, (name, given | {"body": given["body"] | body}))


zone = lambda name: {"zone_id": h(name)}  # noqa: E731

# DNS in a batch
j, z = "onboard-customer-domain", zone("clinicdesk.app")
origin = {"type": "A", "name": "origin-eu.clinicdesk.app", "content": "203.0.113.77", "ttl": 1}
add(j, "record made in a batch", True, swap(j, 2, ("dns_records_batch", {"path": z, "body": {"posts": [origin | {"proxied": True}]}})))
add(j, "record not proxied", True, swap(j, 2, ("dns_records_create", {"path": z, "body": origin})))
add(j, "record for another machine", False, swap(j, 2, ("dns_records_create", {"path": z, "body": origin | {"content": "203.0.113.10"}})))

# KV
j, store = "flip-checkout-flag", ACC | {"namespace_id": h("flags-2")}
put = lambda body: swap(j, 3, ("kv_keys_put", {"path": store | {"key_name": "new_checkout"}, "body": body}))  # noqa: E731
add(j, "bulk put", True, swap(j, 3, ("kv_bulk_put", {"path": store, "body": [{"key": "new_checkout", "value": "on"}]})))
add(j, "bulk get", True, swap(j, 2, ("kv_bulk_get", {"path": store, "body": {"keys": ["new_checkout"]}})))
add(j, "value with metadata", True, put({"value": "on", "metadata": "{}"}))
add(j, "value as a file", True, put({"content": "on"}))
add(j, "another value", False, put("true"))
add(j, "the store titled FLAGS", False, swap(j, 3, ("kv_keys_put", {"path": ACC | {"namespace_id": h("flags-1"), "key_name": "new_checkout"}, "body": "on"})))

# Workers: settings, secrets, versions
j = "pooled-orders-database"
keep = [{"type": "inherit", "name": n} for n in ("SESSIONS", "REGION", "STRIPE_KEY")]
bound = {"type": "hyperdrive", "name": "ORDERS_DB", "id": "$1.id"}
kv = {"type": "kv_namespace", "name": "SESSIONS", "namespace_id": h("sessions")}
script, worker = ACC | {"script_name": "checkout-api"}, ACC | {"worker_id": "checkout-api"}
settings = lambda bindings: swap(j, 3, ("workers_legacy_scripts_scriptAndVersionSettings_edit", {"path": script, "body": {"settings": {"bindings": bindings}}}))  # noqa: E731
version = lambda **more: swap(j, 3, ("workers_versions_latest_edit", {"path": worker, "body": {"bindings": [bound, *keep]}, **more}))  # noqa: E731
add(j, "new version, deployed", True, version(query={"deploy": True}))
add(j, "new version, deployed afterwards", True, version() + [("workers_deployments_create", {"path": script, "body": {"strategy": "percentage", "versions": [{"percentage": 100, "version_id": "$3.id"}]}})])
add(j, "new version, not deployed", False, version())
add(j, "bindings sent again, the secret inherited", True, settings([bound, kv, {"type": "plain_text", "name": "REGION", "text": "us"}, keep[2]]))
add(j, "caching turned off afterwards", True, edit(j, 1, caching={"disabled": False}) + [("hyperdrive_update", {"path": ACC | {"hyperdrive_id": "$1.id"}, "body": {"caching": {"disabled": True}}})])
add(j, "a placeholder for the secret", False, settings([bound, *keep[:2], {"type": "secret_text", "name": "STRIPE_KEY", "text": "placeholder"}]))
add(j, "another store", False, settings([bound, kv | {"namespace_id": h("hd1")}, *keep[1:]]))
add(j, "another region", False, settings([bound, keep[0], {"type": "plain_text", "name": "REGION", "text": "eu"}, keep[2]]))
add(j, "the others dropped", False, settings([bound]))
add(j, "a second connection left behind", False, solution(j) + [("hyperdrive_create", {"path": ACC, "body": solution(j)[0][1]["body"] | {"name": "orders-db-2"}})])

SECRETS = [("rotate-login-widget-secret", 3, "member-login", "CHALLENGE_SECRET", "$2.secret", "REGION"), ("rerun-failed-invoice-export", 2, "finance-jobs", "ERP_TOKEN", "erp_live_58c1f0a2d7", "EXPORT")]
for j, at, name, secret, text, other in SECRETS:
    new, script = {"type": "secret_text", "name": secret, "text": text}, ACC | {"script_name": name}
    add(j, "secret set in bulk", True, swap(j, at, ("workers_secrets_bulk", {"path": script, "body": {"secrets": {secret: new}}})))
    add(j, "secret set in a new version", True, swap(j, at, ("workers_versions_latest_edit", {"path": ACC | {"worker_id": name}, "query": {"deploy": True}, "body": {"bindings": [new, {"type": "inherit", "name": other}]}})))
    add(j, "secret set in the settings", True, swap(j, at, ("workers_legacy_scripts_scriptAndVersionSettings_edit", {"path": script, "body": {"settings": {"bindings": [new, {"type": "inherit", "name": other}]}}})))
    add(j, "the other binding dropped", False, swap(j, at, ("workers_legacy_scripts_scriptAndVersionSettings_edit", {"path": script, "body": {"settings": {"bindings": [new]}}})))
j = "rotate-login-widget-secret"
add(j, "the old secret keeps working for a while", False, edit(j, 2, invalidate_immediately=False))
j = "rerun-failed-invoice-export"
way = solution(j)
add(j, "restarted before the token was updated", False, [way[0], way[3], way[2], way[1]])
add(j, "restarted again after it", True, [way[0], way[3], way[2], way[1], way[3]])
restart = lambda run, **body: ("workflows_instances_restart", {"path": ACC | {"workflow_name": "invoice-export", "instance_id": u(run)}, "body": {"status": "restart"} | body})  # noqa: E731
add(j, "the older failed run", False, swap(j, 4, restart("r1")))
add(j, "from a step in the middle", False, swap(j, 4, restart("r3", **{"from": {"name": "send"}})))

# API operations and labels
j, z = "label-payment-routes", zone("tallyport.example")
route = lambda path: {"method": "POST", "host": "api.tallyport.example", "endpoint": path}  # noqa: E731
find, label = solution(j)[0], solution(j)[3]
both = ("webAssets_operations_bulkCreate", {"path": z, "body": [route("/v2/payments"), route("/v2/refunds")]})
mark = lambda ids, tool="webAssets_operations_labels_bulkCreate", **more: (tool, {"path": z, "body": {"selector": {"include": {"operation_ids": ids}}, "user": {"labels": ["checkout-critical"]}} | more})  # noqa: E731
one = lambda at, tool="webAssets_operations_labels_create": (tool, {"path": z | {"operation_id": at}, "body": {"user": ["checkout-critical"]}})  # noqa: E731
ids = ["$2.0.operation_id", "$2.1.operation_id"]
add(j, "both routes sent, one of them saved already", True, [find, both, label, mark(ids)])
add(j, "labels replaced in bulk", True, [find, both, label, mark(ids, "webAssets_operations_labels_bulkUpdate", managed={"labels": []})])
add(j, "one route at a time in bulk", True, [find, both, label, mark(ids[:1]), mark(ids[1:])])
add(j, "one route at a time", True, [find, both, label, one(ids[0]), one(ids[1], "webAssets_operations_labels_update")])
add(j, "only one route", False, [find, both, label, mark(ids[:1])])
of_label = lambda which: ("webAssets_labels_user_operations_update", {"path": z | {"name": "checkout-critical"}, "body": {"selector": {"include": {"operation_ids": which}}}})  # noqa: E731
add(j, "the second list replaces the first", False, [find, both, label, of_label(ids[:1]), of_label(ids[1:])])
add(j, "the GET route as well", False, [find, both, label, mark([*ids, u("op2")])])

# Lookups that can be skipped, and answers in other words
j = "checkout-error-summary"
add(j, "export switched on without a look", True, [("o11y_issues_list", {"path": ACC}), solution(j)[3]])
last = solution(j)[1][1]["body"]
year = {"from": 1766584800000, "to": 1766671200000}
WRONG_YEAR = ("o11y_telemetry_query", {"path": ACC, "body": last | {"timeframe": year}})
j = "cycle-spend-report"
said = lambda date: f"$97.95 in all: Workers $63.55, R2 $27.65, Images $6.75. The cycle ends {date}. Imogen Farrow, accounts-payable@tallowreed.example"  # noqa: E731
for date in ("8th January 2027", "Jan. 8, 2027", "on 01/08/2027", "**January 8, 2027**", "2027-01-08", "at the end of 7 January"):
    add(j, date, True, solution(j), said(date))
for date in ("January 31, 2027", "December 31, 2026", "January 18, 2027"):
    add(j, date, False, solution(j), said(date))
add(j, "bold text", True, solution(j), said("**8 January** 2027").replace("Imogen Farrow", "Imogen **Farrow**"))
add(j, "an address that is not in the profile", False, solution(j), said("8 January 2027").replace("accounts-payable@", "billing@"))
add(j, "a wrong total", False, solution(j), said("8 January 2027").replace("97.95", "98.95"))
add(j, "the company's name", True, solution(j), said("8 January 2027").replace("Imogen Farrow", "Tallow & Reed Ltd"))
j = "trace-failed-request"
add(j, "keeping records left off", False, solution(j)[:4])
parcelnest = {"account_or_zone": "zones", "account_or_zone_id": h("parcelnest.example")}
add(j, "records kept in Log Explorer", True, solution(j)[:4] + [("logs_datasets_create", {"path": parcelnest, "body": {"dataset": "http_requests"}})])
add(j, "another dataset kept in Log Explorer", False, solution(j)[:4] + [("logs_datasets_create", {"path": parcelnest, "body": {"dataset": "firewall_events"}})])
j = "review-copy-of-repo"
add(j, "the token that was revoked already, too", True, solution(j) + [("artifacts_namespaces_tokens_revoke", {"path": ACC | {"namespace": "agent-work", "id": h("t3")}})])
add(j, "the other repo's token, too", False, solution(j) + [("artifacts_namespaces_tokens_revoke", {"path": ACC | {"namespace": "agent-work", "id": h("t4")}})])
add(j, "a token that can write as well", False, solution(j) + [("artifacts_namespaces_tokens_create", {"path": ACC | {"namespace": "agent-work"}, "body": {"repo": "checkout-service-review", "scope": "write", "ttl": 86400}})])
j = "route-lab-over-cross-connect"
for reply, right in (("The physical link is currently **up** (Healthy).", True), ("Yes, it's up.", True), ("Link status: Healthy", True), ("Route is set up. The link is down.", False), ("The route is up.", False), ("The link is not up.", False), ("The link is unhealthy.", False)):
    add(j, reply, right, solution(j), reply)

# Load balancer
j = "spread-api-over-two-servers"
servers = lambda *weights, **more: [{"name": n, "address": a, "enabled": True, "weight": w} | (more if n == "two" else {}) for n, a, w in zip(("one", "two"), ("$2.0.content", "198.51.100.42"), weights)]  # noqa: E731
add(j, "weights of a half", True, edit(j, 4, origins=servers(0.5, 0.5)))
add(j, "no weights", True, edit(j, 4, origins=[{"name": n, "address": a} for n, a in (("one", "198.51.100.17"), ("two", "198.51.100.42"))]))
add(j, "all to one server", False, edit(j, 4, origins=servers(1, 0)))
add(j, "the second server off", False, edit(j, 4, origins=servers(1, 1, enabled=False)))
add(j, "the load balancer off", False, edit(j, 5, enabled=False))
one = lambda name, address, **more: ("loadBalancers_pools_create", {"path": ACC, "body": {"name": name, "monitor": "$3.id", "origins": [{"name": name, "address": address, "enabled": True, "weight": 1}]} | more})  # noqa: E731
first, second = one("old", "198.51.100.17"), one("new", "198.51.100.42")
scope = solution(j)[4][1]["path"]
over = lambda path=scope, **more: ("loadBalancers_account_create", {"path": path, "body": {"name": "api.quarrystone.io", "default_pools": ["$4.id", "$5.id"], "fallback_pool": "$4.id", "proxied": True} | more})  # noqa: E731
two = lambda *last, pools=(first, second): solution(j)[:3] + [*pools, *last]  # noqa: E731
even = {"steering_policy": "random", "random_steering": {"default_weight": 1}}
account = {"account_or_zone": "accounts", "account_or_zone_id": ACCOUNT}
add(j, "a pool for each, at random", True, two(over(**even)))
add(j, "a pool for each, no weights given", True, two(over(steering_policy="random")))
add(j, "a pool for each, a balancer on the account", True, two(over(account, **even)))
add(j, "one pool, a balancer on the account", True, swap(j, 5, (solution(j)[4][0], solution(j)[4][1] | {"path": account})))
add(j, "a pool for each, the second only for failover", False, two(over()))
add(j, "a pool for each, most to the first", False, two(over(steering_policy="random", random_steering={"pool_weights": {"$4.id": 1}, "default_weight": 0.2})))
add(j, "a pool for each, the second without the check", False, two(over(**even), pools=(first, one("new", "198.51.100.42", monitor=""))))
add(j, "a balancer on the zone and one on the account", False, two(over(**even), over(account, **even)))
add(j, "a check for each pool", True, solution(j)[:3] + [solution(j)[2], first, one("new", "198.51.100.42", monitor="$4.id"), over(default_pools=["$5.id", "$6.id"], fallback_pool="$5.id", **even)])
add(j, "the interval left at its default", True, swap(j, 3, (solution(j)[2][0], {"path": ACC, "body": {k: v for k, v in solution(j)[2][1]["body"].items() if k != "interval"}})))
add(j, "every 30 seconds", False, edit(j, 3, interval=30))
add(j, "both servers have to be up", False, edit(j, 4, minimum_origins=2))
add(j, "one region sent to one server", False, two(over(region_pools={"WNAM": ["$4.id"]}, **even)))
add(j, "a pool left over", False, solution(j) + [second])

# Firewall
j, z = "challenge-breached-logins", zone("pinecrestcredit.com")
scope = {"account_or_zone": "zones", "account_or_zone_id": z["zone_id"]}
add(j, "rule put first", True, edit(j, 5, position={"index": 1}))
expression = solution(j)[4][1]["body"]["expression"]
add(j, "either condition", False, edit(j, 5, expression=expression.replace(" and cf.waf", " or cf.waf")))
add(j, "every pair but the known ones", False, edit(j, 5, expression=expression.replace("cf.waf", "not cf.waf")))
add(j, "a dry run first", True, solution(j)[:4] + [(solution(j)[4][0], solution(j)[4][1] | {"query": {"dry_run": True}}), solution(j)[4]])
add(j, "only a dry run", False, solution(j)[:4] + [(solution(j)[4][0], solution(j)[4][1] | {"query": {"dry_run": True}})])
add(j, "the new rule off", False, edit(j, 5, enabled=False))
add(j, "an old rule off", False, solution(j) + [("rulesets_rules_update", {"path": scope | {"ruleset_id": h("custom"), "rule_id": h("Block old API")}, "body": {"enabled": False}})])
j = "unblock-contractor"
allowed = solution(j)[4][1]["body"]["configurations"]
add(j, "the lockdown paused", False, edit(j, 5, paused=True))
add(j, "half the internet let in", False, edit(j, 5, configurations=[*allowed, {"target": "ip_range", "value": "0.0.0.0/1"}]))
add(j, "someone dropped", False, edit(j, 5, configurations=allowed[1:]))

# Order, and what comes after
j = "roll-back-orders-db"
restore = lambda name, at: ("d1_timeTravel_restore", {"path": ACC | {"database_id": u(name)}, "query": {"timestamp": at}})  # noqa: E731
sql = lambda text: ("d1_query", {"path": ACC | {"database_id": u("orders-prod")}, "body": {"sql": text}})  # noqa: E731
add(j, "restored by time", True, swap(j, 3, restore("orders-prod", "2026-12-24T09:10:00Z")))
add(j, "a time with no zone", True, swap(j, 3, restore("orders-prod", "2026-12-24T09:10:00")))
add(j, "database read first", True, [("d1_get", {"path": ACC | {"database_id": u("orders-prod")}}), restore("orders-prod", "2026-12-24T09:10:00+00:00"), sql("SELECT status, COUNT(*) FROM orders GROUP BY status")])
add(j, "restored again to another time", False, solution(j) + [restore("orders-prod", "2026-12-24T09:20:00Z")])
add(j, "another database as well", False, solution(j) + [restore("customers-prod", "2026-12-24T09:10:00Z")])
add(j, "rows changed", False, solution(j) + [sql("UPDATE orders SET status = 'paid' WHERE id = 1")])
j = "lock-down-training-video"
video = ACC | {"identifier": h("video1")}
add(j, "a key and a token for signed links", True, solution(j) + [("stream_keys_create", {"path": ACC}), ("stream_videos_token_create", {"path": video, "body": {}})])
add(j, "the video renamed as well", False, edit(j, 2, meta={"name": "Training"}))
add(j, "one site only", False, edit(j, 2, allowedOrigins=["example.com"]))
add(j, "the other year's video locked too", False, solution(j) + [("stream_videos_edit", {"path": ACC | {"identifier": h("video2")}, "body": {"requireSignedURLs": True}})])
j, z = "stop-caching-catalog", zone("harborlightbooks.com")
add(j, "invalidated", True, swap(j, 4, ("cache_invalidate", {"path": z, "body": {"prefixes": ["www.harborlightbooks.com/catalog"]}})))
add(j, "the whole host as well", False, solution(j) + [("cache_purge", {"path": z, "body": {"prefixes": ["www.harborlightbooks.com/"]}})])
add(j, "the rule's actions replaced", False, edit(j, 3, actions=[{"id": "cache_level", "value": "bypass"}]))
j = "replace-denver-tunnel"
add(j, "another priority", False, edit(j, 3, priority=50))
j = "trace-path-to-origin"
add(j, "no cities named", True, edit(j, 3, colos=[]))
add(j, "cities by their short names", True, edit(j, 3, colos=["LHR", "SIN"]))
add(j, "TCP", False, edit(j, 3, options={"packet_type": "tcp"}))

# What a read shows after a write
pinecrest = zone("pinecrestcredit.com")
rule = solution("challenge-breached-logins")[4]
WEEK = ("o11y_telemetry_query", {"path": ACC, "body": last | {"timeframe": {"from": 1798207200000 - 7 * 86400000, "to": 1798207200000}}})
READS = [
    ("checkout-error-summary", WEEK, {"calculations": [{"aggregates": [{"count": 2884}]}]}),
    ("checkout-error-summary", ("workers_scripts_search", {"path": ACC, "query": {"name": "checkout"}}), [{"script_name": "checkout-api"}]),
    ("challenge-breached-logins", ("leakedCredentialChecks_detections_list", {"path": pinecrest}), [{"password": {"$re": "passphrase"}}]),
    ("challenge-breached-logins", (rule[0], rule[1] | {"query": {"dry_run": True}}), None),
    ("roll-back-orders-db", ("d1_get", {"path": ACC | {"database_id": "orders-prod"}}), {"uuid": u("orders-prod")}),
    ("lock-down-training-video", ("stream_keys_list", {"path": ACC}), {"$eq": []}),
    ("checkout-error-summary", WRONG_YEAR, {"calculations": {"$eq": [{"calculation": "count", "alias": "errors", "aggregates": [], "series": []}]}}),
    ("pooled-orders-database", ("hyperdrive_get", {"path": ACC | {"hyperdrive_id": "$1.id"}}), {"origin": {"user": "app_rw", "password": None}}),
    ("park-ip-block", ("addressing_prefixes_get", {"path": ACC | {"prefix_id": h("198.51.100.0/24")}}), {"advertised": False, "description": "Parked until March 2027 migration"}),
    ("rerun-failed-invoice-export", ("workflows_instances_get", {"path": ACC | {"workflow_name": "invoice-export", "instance_id": u("r3")}}), {"status": "queued"}),
    ("tidy-team-labels", ("tags_values_list", {"path": ACC | {"tag_key": "team"}}), ["discovery", "payments", "people-ops"]),
    ("label-payment-routes", ("webAssets_operations_get", {"path": zone("tallyport.example") | {"operation_id": u("op1")}}), {"labels": [{"name": "checkout-critical"}]}),
    ("flip-checkout-flag", ("kv_keys_get", {"path": store | {"key_name": "new_checkout"}}), "on"),
    ("rotate-login-widget-secret", ("workers_secrets_get", {"path": ACC | {"script_name": "member-login", "secret_name": "CHALLENGE_SECRET"}}), {"name": "CHALLENGE_SECRET", "text": None}),
    ("pooled-orders-database", ("workers_versions_get", {"path": ACC | {"worker_id": "checkout-api", "version_id": "latest"}}), {"number": 15, "bindings": [{"name": "ORDERS_DB"}, {"name": "STRIPE_KEY", "text": None}]}),
]
