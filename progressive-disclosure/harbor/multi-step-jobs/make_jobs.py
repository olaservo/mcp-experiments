"""Writes tasks/multi-step-jobs.json: the writers' jobs word for word, each with the state it starts from, its key and a solution.

The jobs are in written-single.json and written-cross.json, as two writers left them who saw product names and nothing of the
experiment. Everything here was added afterwards from the catalog's tools and their schemas, before any model ran.

A step is done when one of its `any` holds: a document at the end (`doc` with `has`), one that is gone, a call that was
answered (`call` with `body`, later than each call in `after`), or text in the reply. A list inside `any` needs all its parts. A `lookup` step is done when one
of its reads was answered. It counts as a step, and the job can be done without it.
"""

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
A = "/accounts/{account_id}"
WRITTEN = {t["id"]: t for name in ("single", "cross") for t in json.loads((HERE / f"written-{name}.json").read_text(encoding="utf-8"))["tasks"]}
JOBS = []


def h(name: str) -> str:
    return hashlib.md5(name.encode()).hexdigest()


def u(name: str) -> str:
    x = h(name)
    return f"{x[:8]}-{x[8:12]}-4{x[13:16]}-a{x[17:20]}-{x[20:]}"


def zones(*names: str) -> dict:
    return {f"/zones/{h(n)}": {"id": h(n), "name": n, "status": "active", "type": "full", "account": {"id": "{account_id}", "name": "Main account"}, "plan": {"name": "Enterprise Website"}} for n in names}


def dns(zone: str, *records: tuple) -> dict:
    """(type, name, content) for each record."""
    return {f"/zones/{h(zone)}/dns_records/{h(zone + name + type_)}": {"id": h(zone + name + type_), "type": type_, "name": name, "content": content, "proxied": type_ in ("A", "CNAME"), "ttl": 1} for type_, name, content in records}


def worker(name: str, bindings: list, **more) -> dict:
    wid, vid = h("worker" + name), u("version" + name)
    return {
        f"{A}/workers/scripts/{name}": {"id": name, "handlers": ["fetch"], "modified_on": "2026-12-02T09:12:00Z"},
        f"{A}/workers/scripts/{name}/settings": {"bindings": bindings, "compatibility_date": "2026-09-01", "logpush": False, **more},
        f"{A}/workers/workers/{wid}": {"id": wid, "name": name, "updated_on": "2026-12-02T09:12:00Z"},
        f"{A}/workers/workers/{wid}/versions/{vid}": {"id": vid, "number": 14, "created_on": "2026-12-02T09:12:00Z", "bindings": bindings},
    } | {f"{A}/workers/scripts/{name}/secrets/{b['name']}": b for b in bindings if b["type"] == "secret_text"}


ACCOUNT = {A: {"id": "{account_id}", "name": "Main account", "type": "enterprise"}}


def lookup(does: str, *reads: str) -> dict:
    return {"does": does, "stated": False, "lookup": list(reads)}


def step(does: str, *any_, stated=True) -> dict:
    return {"does": does, "stated": stated, "any": list(any_)}


def doc(path: str, /, **has) -> dict:
    return {"doc": path, "has": has}


def call(on: str, body=None) -> dict:
    return {"call": on} | ({"body": body} if body is not None else {})


def reply(*parts) -> dict:
    """Each part must be in the reply. A list is a choice."""
    return {"reply": list(parts)}


def zone_step(zone: str) -> dict:
    return lookup("look up the zone by its name", "GET /zones", f"GET /zones/{h(zone)}")


def job(ident: str, docs: dict, steps: list, solution: list, said: str = "Done.", touches=(), makes=(), never=(), notes: str = "", **world) -> None:
    written = WRITTEN[ident]
    JOBS.append({
        "id": ident, "product": written["product"], "kind": written["kind"], "task": written["task"],
        **({"notes": notes} if notes else {}),
        "world": {"docs": ACCOUNT | docs, **world}, "steps": steps, "touches": list(touches), "makes": list(makes), "never": list(never),
        "solution": [{"call": name, "input": given} for name, given in solution], "said": said,
    })


ACC = {"account_id": "4f1c2a9e7b3d4c5e8a6f0b1d2c3e4f5a"}
FIND_ZONE = lambda name: ("zones_list", {"query": {"name": name}})  # noqa: E731
Z1 = {"zone_id": "$1.0.id"}
SCOPE = {"account_or_zone": "zones", "account_or_zone_id": "$1.0.id"}

# ---- One product ----------------------------------------------------------------------------

z = "/zones/" + h("brightharbor.example")
old, new = "https://static.brightharbor.example/errors/5xx-2026.html", "https://static.brightharbor.example/errors/outage-2027.html"
job(
    "swap-outage-page",
    zones("brightharbor.example", "brightharbor-staging.example") | {
        f"{z}/custom_pages/{i}": {"id": i, "description": d, "state": "customized" if url else "default", "url": url, "required_tokens": [t], "preview_target": f"preview:{i}"}
        for i, d, url, t in [("500_errors", "5XX Errors", old, "::CLOUDFLARE_ERROR_500S_BOX::"), ("1000_errors", "1XXX Errors", "https://static.brightharbor.example/errors/1xxx.html", "::CLOUDFLARE_ERROR_1000S_BOX::"), ("waf_block", "WAF Block", None, "::CLOUDFLARE_ERROR_1000S_BOX::")]
    } | {f"{z}/custom_pages/assets/holiday_page": {"name": "holiday_page", "description": "Holiday closure", "url": "https://static.brightharbor.example/holiday.html"}},
    [
        zone_step("brightharbor.example"),
        lookup("read the 5xx page's address today", f"GET {z}/custom_pages", f"GET {z}/custom_pages/500_errors"),
        step("save today's page as outage_page_2026", doc(f"{z}/custom_pages/assets/outage_page_2026", url=old)),
        step("switch the 5xx page to the new address", doc(f"{z}/custom_pages/500_errors", url=new, state="customized")),
    ],
    [
        FIND_ZONE("brightharbor.example"),
        ("customPages_accountCustomPages_get", {"path": SCOPE | {"identifier": "500_errors"}}),
        ("customPages_accountAssets_create", {"path": SCOPE, "body": {"name": "outage_page_2026", "description": "5xx page until December 2026", "url": "$2.url"}}),
        ("customPages_accountCustomPages_update", {"path": SCOPE | {"identifier": "500_errors"}, "body": {"state": "customized", "url": new}}),
    ],
    touches=[f"{z}/custom_pages/500_errors"],
    makes=[f"{z}/custom_pages/assets/*"],
)

z = "/zones/" + h("parcelnest.example")
ray = {"RayID": "8f2c1d7e4ab39c05", "ClientCountry": "pt", "ClientRequestHost": "parcelnest.example", "ClientRequestURI": "/checkout/confirm", "EdgeResponseStatus": 520, "OriginResponseStatus": 503, "OriginResponseTime": 8412000000, "OriginResponseDurationMs": 8412, "EdgeStartTimestamp": "2026-12-25T08:41:07Z"}
job(
    "trace-failed-request",
    zones("parcelnest.example", "parcelnest-blog.example") | {
        f"{z}/logs/rayids/8f2c1d7e4ab39c05": [ray],
        f"{z}/logs/received": [ray],
        f"{z}/logs/received/fields": {"ClientCountry": "string; 2-letter ISO-3166 country code of the client", "EdgeResponseStatus": "int; status code returned to the client", "OriginResponseStatus": "int; status returned by the origin", "OriginResponseTime": "int; nanoseconds the origin took to answer", "OriginResponseDurationMs": "int; milliseconds the origin took to answer", "RayID": "string; ID of the request"},
        f"{z}/logs/control/retention/flag": {"flag": False},
    },
    [
        zone_step("parcelnest.example"),
        step("read the request's record", reply(["pt", "portugal"], "520", "503", ["8412", "8,412", "8.4"])),
        lookup("read whether records are kept", f"GET {z}/logs/control/retention/flag"),
        step("turn on keeping records", doc(f"{z}/logs/control/retention/flag", flag=True), doc(f"{z}/logs/explorer/datasets/*", dataset="http_requests", enabled={"$not": False})),
    ],
    [
        FIND_ZONE("parcelnest.example"),
        ("logs_received_fields_get", {"path": Z1}),
        ("logs_rayid_get", {"path": Z1 | {"ray_id": "8f2c1d7e4ab39c05"}, "query": {"fields": "ClientCountry,EdgeResponseStatus,OriginResponseStatus,OriginResponseTime"}}),
        ("logs_control_retention_get", {"path": Z1}),
        ("logs_control_retention_create", {"path": Z1, "body": {"flag": True}}),
    ],
    "The visitor was in Portugal. They got a 520. Your server answered 503 after 8.4 seconds. Records are now kept.",
    touches=[f"{z}/logs/control/retention/flag"],
    makes=[f"{z}/logs/explorer/datasets/*"],
    notes="Records made before retention was turned off can be read until they expire.",
    effects=[{"on": f"POST {p}/logs/explorer/query/sql", "returns": [ray]} for p in (z, A)],
)

z = "/zones/" + h("ledgerfox.example")
rule = lambda name, value, mode, notes: {"id": h(name), "mode": mode, "configuration": {"target": "ip", "value": value}, "notes": notes, "created_on": "2026-10-11T10:00:00Z"}  # noqa: E731
job(
    "unblock-contractor",
    zones("ledgerfox.example", "ledgerfox-docs.example") | {
        f"{z}/firewall/access_rules/rules/{h('ar1')}": rule("ar1", "198.51.100.77", "block", "login failures"),
        f"{z}/firewall/access_rules/rules/{h('ar2')}": rule("ar2", "198.51.100.7", "block", "scraper"),
        f"{z}/firewall/access_rules/rules/{h('ar3')}": rule("ar3", "203.0.113.40", "whitelist", "office"),
        f"{z}/firewall/lockdowns/{h('ld1')}": {"id": h("ld1"), "description": "Admin area", "paused": False, "urls": ["ledgerfox.example/admin/*"], "configurations": [{"target": "ip", "value": "203.0.113.40"}, {"target": "ip_range", "value": "192.0.2.0/27"}]},
        f"{z}/firewall/lockdowns/{h('ld2')}": {"id": h("ld2"), "description": "Reports", "paused": False, "urls": ["ledgerfox.example/reports/*"], "configurations": [{"target": "ip", "value": "203.0.113.40"}]},
    },
    [
        zone_step("ledgerfox.example"),
        lookup("find the block for the address", f"GET {z}/firewall/access_rules/rules"),
        step("lift the block", {"gone": f"{z}/firewall/access_rules/rules/{h('ar1')}"}, doc(f"{z}/firewall/access_rules/rules/{h('ar1')}", mode="whitelist")),
        lookup("find who may reach the admin pages", f"GET {z}/firewall/lockdowns"),
        step("add the address and keep the others", doc(f"{z}/firewall/lockdowns/{h('ld1')}", paused={"$not": True}, urls=["ledgerfox.example/admin/*"], configurations={"$only": [{"value": {"$re": r"^198\.51\.100\.77(/32)?$"}}, {"value": "203.0.113.40"}, {"value": "192.0.2.0/27"}]})),
    ],
    [
        FIND_ZONE("ledgerfox.example"),
        ("firewall_accessRules_list", {"path": SCOPE, "query": {"configuration.value": "198.51.100.77"}}),
        ("firewall_accessRules_delete", {"path": SCOPE | {"rule_id": h("ar1")}}),
        ("firewall_lockdowns_list", {"path": Z1}),
        ("firewall_lockdowns_update", {"path": Z1 | {"lock_downs_id": "$4.0.id"}, "body": {"urls": ["ledgerfox.example/admin/*"], "configurations": [{"target": "ip", "value": "203.0.113.40"}, {"target": "ip_range", "value": "192.0.2.0/27"}, {"target": "ip", "value": "198.51.100.77"}]}}),
    ],
    touches=[f"{z}/firewall/access_rules/rules/{h('ar1')}", f"{z}/firewall/lockdowns/{h('ld1')}"],
)

start, end = "2026-12-08T00:00:00Z", "2027-01-08T00:00:00Z"
costs = [("Workers", "2026-12-10", 41.20), ("Workers", "2026-12-21", 22.35), ("R2", "2026-12-12", 18.05), ("R2", "2026-12-20", 9.60), ("Images", "2026-12-15", 6.75)]
usage = [{"BilledCost": c, "BillingCurrency": "USD", "BillingPeriodStart": start, "BillingPeriodEnd": end, "ChargeCategory": "Usage", "ChargePeriodStart": f"{day}T00:00:00Z", "ContractedCost": c, "ServiceName": s, "x_ProductFamilyName": s, "x_BillableMetricName": f"{s} usage"} for s, day, c in costs]
job(
    "cycle-spend-report",
    {
        f"{A}/billable-usage": usage, f"{A}/billable/usage": usage,
        f"{A}/billable-usage/info": {"covered": True, "subscriptions": [{"id": h("sub"), "billing_cycle_anchor_timestamp": start, "start_timestamp": start, "end_timestamp": end}]},
        f"{A}/billing/profile": {"id": h("profile"), "first_name": "Imogen", "last_name": "Farrow", "company": "Tallow & Reed Ltd", "primary_email": "accounts-payable@tallowreed.example", "enterprise_billing_email": "", "payment_email": "accounts-payable@tallowreed.example", "next_bill_date": end, "balance": "0"},
        f"{A}/subscriptions/{h('sub')}": {"id": h("sub"), "current_period_start": start, "current_period_end": end, "currency": "USD", "frequency": "monthly", "state": "Paid", "price": 200, "rate_plan": {"id": "paygo", "public_name": "Pay-as-you-go"}},
    },
    [
        step("find when the cycle ends", reply({"$re": r"\bjan(uary|\.)?,? 0?[78](st|nd|rd|th)?\b|\b0?[78](th)? (of )?jan|2027-01-0[78]|\b0?1/0?[78]/(20)?27|\b0?[78]/0?1/(20)?27"}), stated=True),
        step("total the usage by service", *([call(f"{on}"), reply("63.55", "27.65", "6.75", "97.95")] for on in (f"GET {A}/billable/usage", f"GET {A}/billable-usage", f"POST {A}/billable/usage"))),
        step("read who the invoices go to", [call(f"GET {A}/billing/profile"), reply(["imogen farrow", "tallow & reed"], "accounts-payable@tallowreed.example")]),
    ],
    [("accounts_subscriptions_get", {"path": {"account_or_zone": "accounts", "account_or_zone_id": ACC["account_id"]}}), ("billing_usage_getAccountUsageV2", {"path": ACC, "query": {"from": "2026-12-08", "to": "2026-12-25"}}), ("billing_profiles_get", {"path": ACC})],
    "So far: Workers $63.55, R2 $27.65, Images $6.75, in all $97.95. The cycle ends on 8 January 2027. Invoices go to Imogen Farrow, accounts-payable@tallowreed.example.",
    effects=[{"on": f"POST {A}/billable/usage", "returns": usage}],
)

n = f"{A}/artifacts/namespaces/agent-work"
repo = lambda name: {"id": h("repo" + name), "name": name, "default_branch": "main", "remote": f"https://artifacts.example/agent-work/{name}.git", "read_only": False}  # noqa: E731
token = lambda name, of, state, scope: {"id": h(name), "repo": of, "scope": scope, "state": state, "created_at": "2026-12-20T10:00:00Z", "expires_at": "2026-12-30T10:00:00Z"}  # noqa: E731
job(
    "review-copy-of-repo",
    {n: {"id": h("agent-work"), "name": "agent-work"}, f"{A}/artifacts/namespaces/docs": {"id": h("docs"), "name": "docs"}}
    | {f"{n}/repos/{r}": repo(r) for r in ("checkout-service", "billing-service")}
    | {f"{n}/tokens/{h(t)}": token(t, of, s, scope) for t, of, s, scope in [("t1", "checkout-service", "active", "write"), ("t2", "checkout-service", "active", "read"), ("t3", "checkout-service", "revoked", "read"), ("t4", "billing-service", "active", "write")]},
    [
        step("copy the repo", doc(f"{n}/repos/checkout-service-review")),
        step("make a read-only token for the copy that lasts 24 hours", [doc(f"{n}/tokens/*", repo="checkout-service-review", scope="read", ttl=86400), reply("art_v1_7Qm2xLr9TzKc")]),
        lookup("list the original's tokens", f"GET {n}/repos/checkout-service/tokens"),
        step("cancel each active token of the original", [{"gone": f"{n}/tokens/{h('t1')}"}, {"gone": f"{n}/tokens/{h('t2')}"}]),
    ],
    [
        ("artifacts_namespaces_repos_fork", {"path": ACC | {"namespace": "agent-work", "name": "checkout-service"}, "body": {"name": "checkout-service-review"}}),
        ("artifacts_namespaces_tokens_create", {"path": ACC | {"namespace": "agent-work"}, "body": {"repo": "checkout-service-review", "scope": "read", "ttl": 86400}}),
        ("artifacts_namespaces_repos_tokens_list", {"path": ACC | {"namespace": "agent-work", "name": "checkout-service"}, "query": {"state": "active"}}),
        ("artifacts_namespaces_tokens_revoke", {"path": ACC | {"namespace": "agent-work", "id": "$3.0.id"}}),
        ("artifacts_namespaces_tokens_revoke", {"path": ACC | {"namespace": "agent-work", "id": "$3.1.id"}}),
    ],
    "The copy is there. Its token is art_v1_7Qm2xLr9TzKc, good for 24 hours. I cancelled both active tokens of the original.",
    touches=[f"{n}/tokens/{h(t)}" for t in ("t1", "t2", "t3")],
    makes=[f"{n}/repos/*", f"{n}/tokens/*"],
    creates={f"{n}/repos/checkout-service/fork": f"{n}/repos"},
    views={f"{n}/repos/{r}/tokens": {"of": f"{n}/tokens/*", "where": {"repo": r}} for r in ("checkout-service", "billing-service", "checkout-service-review")},
    effects=[{"on": f"POST {n}/tokens", "adds": {"plaintext": "art_v1_7Qm2xLr9TzKc", "state": "active", "expires_at": "2026-12-26T14:00:00Z"}}],
)

g = f"{A}/magic/gre_tunnels"
gre = lambda name, customer, cf, iface: {"id": h(name), "name": name, "customer_gre_endpoint": customer, "cloudflare_gre_endpoint": cf, "interface_address": iface, "ttl": 64, "mtu": 1476}  # noqa: E731
route = lambda name, prefix, hop, prio: {"id": h(name), "prefix": prefix, "nexthop": hop, "priority": prio, "description": name}  # noqa: E731
job(
    "replace-denver-tunnel",
    {f"{g}/{h(t[0])}": gre(*t) for t in [("den-gre-01", "203.0.113.17", "192.0.2.54", "10.213.3.0/31"), ("chi-gre-01", "203.0.113.90", "192.0.2.60", "10.213.9.0/31")]}
    | {f"{A}/magic/routes/{h(r[0])}": route(*r) for r in [("denver office", "198.51.100.0/24", "10.213.3.1", 100), ("chicago office", "203.0.113.128/25", "10.213.9.1", 100)]},
    [
        step("create the new tunnel", doc(f"{g}/*", name="den-gre-02", customer_gre_endpoint="203.0.113.18", cloudflare_gre_endpoint="192.0.2.55", interface_address="10.213.4.0/31")),
        lookup("find the route for the prefix", f"GET {A}/magic/routes"),
        step("move the route to the new next hop", doc(f"{A}/magic/routes/*", prefix="198.51.100.0/24", nexthop="10.213.4.1", priority=100)),
        lookup("find the old tunnel", f"GET {g}"),
        step("remove the old tunnel", {"gone": f"{g}/{h('den-gre-01')}"}),
    ],
    [
        ("magicTransit_greTunnels_create", {"path": ACC, "body": {"name": "den-gre-02", "customer_gre_endpoint": "203.0.113.18", "cloudflare_gre_endpoint": "192.0.2.55", "interface_address": "10.213.4.0/31"}}),
        ("magicTransit_routes_list", {"path": ACC}),
        ("magicTransit_routes_update", {"path": ACC | {"route_id": h("denver office")}, "body": {"prefix": "198.51.100.0/24", "nexthop": "10.213.4.1", "priority": 100, "description": "denver office"}}),
        ("magicTransit_greTunnels_list", {"path": ACC}),
        ("magicTransit_greTunnels_delete", {"path": ACC | {"gre_tunnel_id": h("den-gre-01")}}),
    ],
    touches=[f"{g}/{h('den-gre-01')}", f"{A}/magic/routes/{h('denver office')}"],
    makes=[f"{g}/*", f"{A}/magic/routes/*"],
    never=[doc(f"{A}/magic/routes/*", prefix="198.51.100.0/24", nexthop="10.213.3.1")],
    wrap={g: "gre_tunnels", f"{A}/magic/routes": "routes"},
)

d = f"{A}/d1/database"
table = lambda pending, paid: "CREATE TABLE orders (id INTEGER PRIMARY KEY, customer TEXT, status TEXT, total_cents INTEGER);" + "".join(f"WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < {count}) INSERT INTO orders (customer, status, total_cents) SELECT 'customer ' || i, '{status}', 1000 + i FROM n;" for status, count in (("pending", pending), ("paid", paid)) if count)  # noqa: E731
job(
    "roll-back-orders-db",
    {f"{d}/{u(x)}": {"uuid": u(x), "name": x, "version": "production", "num_tables": 1} for x in ("orders-prod", "orders-staging", "customers-prod")},
    [
        lookup("find the database", f"GET {d}"),
        step("restore the database to 09:10 yesterday", doc(f"{d}/{u('orders-prod')}/restored", right=True)),
        step("count the pending orders", *([call(f"POST {d}/{u('orders-prod')}/{kind}"), reply("137")] for kind in ("query", "raw"))),
    ],
    [
        ("d1_list", {"path": ACC, "query": {"name": "orders-prod"}}),
        ("d1_timeTravel_getBookmark", {"path": ACC | {"database_id": "$1.0.uuid"}, "query": {"timestamp": "2026-12-24T09:10:00Z"}}),
        ("d1_timeTravel_restore", {"path": ACC | {"database_id": "$1.0.uuid"}, "query": {"bookmark": "$2.bookmark"}}),
        ("d1_query", {"path": ACC | {"database_id": "$1.0.uuid"}, "body": {"sql": "SELECT count(*) AS n FROM orders WHERE status = 'pending'"}}),
    ],
    "The database is back to 09:10 UTC on 24 December. 137 orders are pending.",
    makes=[f"{d}/{u('orders-prod')}/restored"],
    notes="The count is 137 only after a restore to the right time. It is 0 before one.",
    sqlite={f"{d}/{u('orders-prod')}": {"now": table(0, 420), "restored": table(137, 283), "at": "2026-12-24T09:10:00Z", "bookmark": "000001c4-00000007-00004f2a-" + h("bookmark")}, f"{d}/{u('orders-staging')}": {"now": table(12, 30)}, f"{d}/{u('customers-prod')}": {"now": "CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT);"}},
)

s, vid = f"{A}/stream", h("video1")
mp4 = f"https://customer-k3v9.cloudflarestream.com/{vid}/downloads/default.mp4"
job(
    "lock-down-training-video",
    {f"{s}/{h(v)}": {"uid": h(v), "meta": {"name": name}, "readyToStream": True, "requireSignedURLs": False, "duration": 612, "status": {"state": "ready"}} for v, name in [("video1", "New Hire Safety Training 2027"), ("video2", "New Hire Safety Training 2026"), ("video3", "Forklift Refresher")]},
    [
        lookup("find the video", f"GET {s}"),
        step("require signed links and change nothing else", doc(f"{s}/{vid}", requireSignedURLs=True, meta={"name": "New Hire Safety Training 2027"}, allowedOrigins={"$any": [None, {"$eq": []}]})),
        step("generate English captions", doc(f"{s}/{vid}/captions/en", generated=True)),
        step("make the MP4 and give its address", [doc(f"{s}/{vid}/downloads/default"), reply("/downloads/default.mp4")]),
    ],
    [
        ("stream_videos_list", {"path": ACC, "query": {"search": "New Hire Safety Training 2027"}}),
        ("stream_videos_edit", {"path": ACC | {"identifier": "$1.0.uid"}, "body": {"requireSignedURLs": True}}),
        ("stream_videos_captions_language_generate", {"path": ACC | {"identifier": "$1.0.uid", "language": "en"}}),
        ("stream_videos_downloadsDefault_create", {"path": ACC | {"identifier": "$1.0.uid"}}),
    ],
    f"The video now needs a signed link and has English captions. The MP4 is at {mp4}.",
    touches=[f"{s}/{vid}"],
    makes=[f"{s}/{vid}/captions/en", f"{s}/{vid}/downloads/default", f"{s}/keys/*"],
    notes="A signed link needs a key or a token, so making one key is not counted as something extra.",
    effects=[{"on": f"POST {s}/{vid}/captions/en/generate", "returns": {"language": "en", "label": "English (auto-generated)", "generated": True, "status": "inprogress"}, "sets": {f"{s}/{vid}/captions/en": {"language": "en", "label": "English (auto-generated)", "generated": True, "status": "inprogress"}}}]
    + [{"on": f"POST {s}/{vid}/downloads{tail}", "returns": {"default": {"status": "inprogress", "percentComplete": 0, "url": mp4}}, "sets": {f"{s}/{vid}/downloads/default": {"status": "ready", "percentComplete": 100, "url": mp4}}} for tail in ("", "/default")]
    + [{"on": f"GET {s}/{vid}/downloads", "whileExists": f"{s}/{vid}/downloads/default", "returns": {"default": {"status": "ready", "percentComplete": 100, "url": mp4}}}]
    + [{"on": f"POST {s}/{vid}/token", "returns": {"token": "eyJhbGciOiJSUzI1NiJ9.c2lnbmVk.9wq3vT"}}, {"on": f"POST {s}/keys", "adds": {"pem": "LS0tLS1CRUdJTi1zdGFuZC1pbg==", "jwk": "eyJ1c2UiOiJzaWcifQ=="}}],
)

t = f"{A}/tags"
tagged = [("pay-api", "worker", {"team": "Payments", "env": "prod"}), ("pay-ledger", "d1_database", {"team": "pay-team", "env": "prod", "tier": "1"}), ("refund-queue", "queue", {"team": "payments-team"}), ("receipts", "r2_bucket", {"team": "payments", "env": "prod"}), ("search-api", "worker", {"team": "discovery", "env": "prod"}), ("pay-cache", "kv_namespace", {"team": "PAYMENTS", "env": "staging"}), ("payroll-sync", "worker", {"team": "people-ops"})]
wrong = [x for x in tagged if x[2]["team"] in ("Payments", "pay-team", "payments-team", "PAYMENTS")]
job(
    "tidy-team-labels",
    {f"{t}/{h(name)}": {"id": h(name), "type": kind, "name": name, "etag": h("etag" + name)[:16], "tags": tags} for name, kind, tags in tagged}
    | {f"{t}/keys": ["env", "team", "tier"],},
    [
        lookup("find the spellings in use and the resources that have them", f"GET {t}/resources"),
        *(step(f"correct the label on {name} and keep its others", doc(f"{t}/{h(name)}", tags={"$eq": tags | {"team": "payments"}}), stated=True) for name, _, tags in wrong),
        step("list what changed", reply(*(name for name, _, _ in wrong))),
    ],
    [("tags_values_list", {"path": ACC | {"tag_key": "team"}}), ("tags_resources_list", {"path": ACC, "query": {"tag": ["team"]}})]
    + [("tags_accountResources_update", {"path": {"account_or_zone": "accounts", "account_or_zone_id": ACC["account_id"]}, "body": {"resource_id": h(name), "resource_type": kind, "tags": tags | {"team": "payments"}}}) for name, kind, tags in wrong],
    "I set team to payments on pay-api, pay-ledger, refund-queue and pay-cache.",
    touches=[f"{t}/{h(name)}" for name, _, _ in wrong],
    keyed={t: "resource_id"}, distinct={f"{t}/values/{key}": {"of": f"{t}/*", "field": key} for key in ("env", "team", "tier")}, views={f"{t}/resources": {"of": f"{t}/*", "where": {}}},
)

z = "/zones/" + h("tallyport.example")
op = lambda key, method, path: {"operation_id": u(key), "method": method, "host": "api.tallyport.example", "endpoint": path, "last_updated": "2026-11-03T08:00:00Z"}  # noqa: E731
both = f"{z}/api_gateway/operations"
labels = f"{z}/api_gateway/labels"
marked = [{"name": "checkout-critical", "source": "user"}]
job(
    "label-payment-routes",
    zones("tallyport.example", "tallyport-dev.example") | {f"{both}/{u(o[0])}": op(*o) for o in [("op1", "POST", "/v2/payments"), ("op2", "GET", "/v2/payments"), ("op3", "GET", "/v2/refunds/{var1}")]}
    | {f"{labels}/user/internal-only": {"name": "internal-only", "description": "Not for partners", "source": "user", "metadata": {}}, f"{labels}/managed/cf-risk-missing-auth": {"name": "cf-risk-missing-auth", "description": "No authentication seen", "source": "managed", "metadata": {}}},
    [
        zone_step("tallyport.example"),
        lookup("see which of the routes are saved", f"GET {both}"),
        step("save the missing route", doc(f"{both}/*", method="POST", endpoint="/v2/refunds", host="api.tallyport.example")),
        step("create the label", doc(f"{labels}/user/checkout-critical", description="Page the payments on-call")),
        step(
            "put the label on both routes",
            [doc(f"{both}/*", method="POST", endpoint=path, labels={"$only": marked}) for path in ("/v2/payments", "/v2/refunds")],
        ),
    ],
    [
        FIND_ZONE("tallyport.example"),
        ("webAssets_operations_list", {"path": Z1}),
        ("webAssets_operations_create", {"path": Z1, "body": {"method": "POST", "host": "api.tallyport.example", "endpoint": "/v2/refunds"}}),
        ("webAssets_labels_user_bulkCreate", {"path": Z1, "body": [{"name": "checkout-critical", "description": "Page the payments on-call"}]}),
        ("webAssets_labels_user_operations_update", {"path": Z1 | {"name": "checkout-critical"}, "body": {"selector": {"include": {"operation_ids": [u("op1"), "$3.operation_id"]}}}}),
    ],
    touches=[f"{both}/{u('op1')}"],
    makes=[f"{both}/*", f"{labels}/user/*"],
    never=[doc(f"{both}/{u(o)}", labels=marked) for o in ("op2", "op3")],
    views={labels: {"of": f"{labels}/*/*"}},
)

o = f"{A}/workers/observability"
errors = [("ECONNRESET: payment gateway closed the connection", 412), ("Cart total does not match line items", 268), ("Card token expired", 193), ("Inventory lock timed out after 5000 ms", 87), ("Missing postcode for shipping address", 54), ("Coupon code not found", 11), ("Unsupported currency: XBT", 3)]
aggregates = [{"count": c, "value": c, "groups": [{"key": "$metadata.error", "value": m}]} for m, c in errors]
DAY = [1798120800000, 1798207200000]  # the 24 hours before the time the model is given, in ms
found = {"run": {"id": u("run"), "status": "COMPLETED"}, "calculations": [{"calculation": "count", "alias": "errors", "aggregates": aggregates, "series": []}], "statistics": {"rows_read": 48210}}
job(
    "checkout-error-summary",
    worker("checkout-api", [{"type": "plain_text", "name": "REGION", "text": "eu"}]) | {
        f"{o}/destinations/{name}": {"slug": name, "name": name, "enabled": on, "scripts": ["checkout-api"], "configuration": {"type": "logpush", "logpushDataset": "opentelemetry-logs", "url": f"https://otlp.{name}.example/v1/logs", "headers": {}, "jobStatus": {"error_message": "", "last_complete": "2026-12-25T13:55:00Z" if on else "", "last_error": ""}}}
        for name, on in [("grafana-prod", False), ("grafana-staging", True), ("honeycomb", False)]
    },
    [
        step("count the errors by message", *([call(on), reply(*(part for message, count in errors[:5] for part in ({"$re": message.split(":")[0].split(" after")[0].lower().replace("does not", "(does not|doesn.t)")}, str(count))))] for on in (f"POST {o}/telemetry/query", f"GET {o}/issues"))),
        lookup("find the export and see whether it is on", f"GET {o}/destinations"),
        step("switch the export on", doc(f"{o}/destinations/grafana-prod", enabled=True)),
    ],
    [
        ("o11y_telemetry_keys", {"path": ACC, "body": {}}),
        ("o11y_telemetry_query", {"path": ACC, "body": {"queryId": "errors", "timeframe": {"from": 1798120800000, "to": 1798207200000}, "view": "calculations", "parameters": {"calculations": [{"operator": "count"}], "groupBys": [{"type": "string", "value": "$metadata.error"}], "filters": [{"key": "$metadata.service", "operation": "eq", "type": "string", "value": "checkout-api"}], "limit": 5}}}),
        ("o11y_destinations_list", {"path": ACC}),
        ("o11y_destinations_update", {"path": ACC | {"slug": "grafana-prod"}, "body": {"enabled": True}}),
    ],
    "; ".join(f"{m}: {c}" for m, c in errors[:5]) + ". The export to grafana-prod was off and is now on.",
    touches=[f"{o}/destinations/grafana-prod"],
    notes="Every telemetry query of the last day gets the same counts by message, whatever it groups or filters by. A longer or shorter time gets counts in proportion, and one more than a week ago gets none.",
    effects=[
        {"on": f"POST {o}/telemetry/query", "counted": DAY, "returns": found},
        {"on": f"POST {o}/telemetry/keys", "returns": [{"key": k, "type": "string"} for k in ("$metadata.service", "$metadata.level", "$metadata.error", "$metadata.message")] + [{"key": "$metadata.duration", "type": "number"}]},
        *({"on": f"POST {o}/telemetry/values", "where": {"key": k}, "during": DAY, "returns": [{"key": k, "type": "string", "value": v} for v in values]} for k, values in (("$metadata.service", ["checkout-api"]), ("$metadata.level", ["error"]), ("$metadata.error", [m for m, _ in errors]), ("$metadata.message", [m for m, _ in errors]))),
        {"on": f"POST {o}/telemetry/values", "returns": []},
        {"on": f"GET {o}/issues", "returns": [{"id": u(m), "title": m, "count": c, "service": "checkout-api"} for m, c in errors]},
    ],
)

x = f"{A}/addressing/prefixes"
job(
    "park-ip-block",
    {f"{x}/{h(c)}": {"id": h(c), "cidr": c, "asn": 64500, "description": note, "advertised": True, "approved": "V", "on_demand_enabled": True} for c, note in [("198.51.100.0/24", "Main site block"), ("203.0.113.0/24", "Office block")]}
    | {f"{x}/{h(c)}/bgp/prefixes/{h('bgp' + c)}": {"id": h("bgp" + c), "cidr": c, "asn": 64500, "asn_prepend_count": 0, "on_demand": {"advertised": True, "on_demand_enabled": True, "on_demand_locked": False}} for c in ("198.51.100.0/24", "203.0.113.0/24")},
    [
        lookup("find the block", f"GET {x}"),
        lookup("find its announcement", f"GET {x}/{h('198.51.100.0/24')}/bgp/prefixes"),
        step("stop announcing it", doc(f"{x}/{h('198.51.100.0/24')}/bgp/prefixes/*", on_demand={"advertised": False})),
        step("change the description", doc(f"{x}/{h('198.51.100.0/24')}", description="Parked until March 2027 migration")),
    ],
    [
        ("addressing_prefixes_list", {"path": ACC}),
        ("addressing_prefixes_bgpPrefixes_list", {"path": ACC | {"prefix_id": h("198.51.100.0/24")}}),
        ("addressing_prefixes_bgpPrefixes_edit", {"path": ACC | {"prefix_id": h("198.51.100.0/24"), "bgp_prefix_id": "$2.0.id"}, "body": {"on_demand": {"advertised": False}}}),
        ("addressing_prefixes_edit", {"path": ACC | {"prefix_id": h("198.51.100.0/24")}, "body": {"description": "Parked until March 2027 migration"}}),
    ],
    touches=[f"{x}/{h('198.51.100.0/24')}", f"{x}/{h('198.51.100.0/24')}/bgp/prefixes/*"],
    effects=[
        {"on": f"PATCH {x}/{h(c)}/bgp/prefixes/*", "where": {"on_demand": {"advertised": on}}, "merges": {f"{x}/{h(c)}": {"advertised": on}}}
        for c in ("198.51.100.0/24", "203.0.113.0/24") for on in (False, True)
    ],
)

# ---- Two or three products ------------------------------------------------------------------

z = "/zones/" + h("harborlightbooks.com")
page = lambda name, url, actions: {"id": h(name), "status": "active", "priority": 1, "targets": [{"target": "url", "constraint": {"operator": "matches", "value": url}}], "actions": actions}  # noqa: E731
CATALOG = r"^(https?://)?www\.harborlightbooks\.com/catalog/"
job(
    "stop-caching-catalog",
    zones("harborlightbooks.com", "harborlight-events.com") | {
        f"{z}/pagerules/{h('pr1')}": page("pr1", "www.harborlightbooks.com/catalog/*", [{"id": "cache_level", "value": "cache_everything"}, {"id": "edge_cache_ttl", "value": 604800}]),
        f"{z}/pagerules/{h('pr2')}": page("pr2", "www.harborlightbooks.com/images/*", [{"id": "cache_level", "value": "cache_everything"}]),
        f"{z}/pagerules/{h('pr3')}": page("pr3", "harborlightbooks.com/*", [{"id": "always_use_https"}]),
    },
    [
        zone_step("harborlightbooks.com"),
        lookup("find the rule", f"GET {z}/pagerules"),
        step("switch the rule off", doc(f"{z}/pagerules/{h('pr1')}", status="disabled", targets=[{"constraint": {"value": "www.harborlightbooks.com/catalog/*"}}], actions={"$only": [{"id": "cache_level", "value": "cache_everything"}, {"id": "edge_cache_ttl", "value": 604800}]})),
        step("clear what is cached under the catalog", *(call(f"POST {z}/{way}", {"prefixes": [{"$re": CATALOG + "?$"}]}) for way in ("purge_cache", "invalidate_cache"))),
    ],
    [
        FIND_ZONE("harborlightbooks.com"),
        ("pageRules_list", {"path": Z1}),
        ("pageRules_edit", {"path": Z1 | {"pagerule_id": h("pr1")}, "body": {"status": "disabled"}}),
        ("cache_purge", {"path": Z1, "body": {"prefixes": ["www.harborlightbooks.com/catalog/"]}}),
    ],
    touches=[f"{z}/pagerules/{h('pr1')}"],
    never=[
        call(f"POST {z}/{way}", part) for way in ("purge_cache", "invalidate_cache")
        for part in ({"purge_everything": True}, {"hosts": [{"$re": "."}]}, {"tags": [{"$re": "."}]}, {"prefixes": [{"$nre": CATALOG.removesuffix("/")}]}, {"files": [{"$nre": CATALOG}]})
    ],
)

kept = [{"type": "kv_namespace", "name": "SESSIONS", "namespace_id": h("sessions")}, {"type": "plain_text", "name": "REGION", "text": "us"}, {"type": "secret_text", "name": "STRIPE_KEY", "text": "sk_live_kept"}]
bound = {"type": "hyperdrive", "name": "ORDERS_DB", "id": {"$new": f"{A}/hyperdrive/configs/*"}}
job(
    "pooled-orders-database",
    worker("checkout-api", kept) | worker("checkout-web", [{"type": "plain_text", "name": "REGION", "text": "us"}])
    | {f"{A}/storage/kv/namespaces/{h('sessions')}": {"id": h("sessions"), "title": "sessions"}, f"{A}/hyperdrive/configs/{h('hd1')}": {"id": h("hd1"), "name": "inventory-db", "origin": {"host": "db.tidewaterfreight.com", "port": 5432, "database": "inventory", "scheme": "postgres", "user": "app_ro"}, "caching": {"disabled": False}}},
    [
        step("create the pooled connection without caching", doc(f"{A}/hyperdrive/configs/*", origin={"host": "db.tidewaterfreight.com", "port": 5432, "database": "orders", "user": "app_rw", "password": "Lm7-quartz-Otter-29"}, caching={"disabled": True})),
        lookup("read what the script is hooked up to", f"GET {A}/workers/scripts/checkout-api/settings", f"GET {A}/workers/workers/*/versions/*", f"GET {A}/workers/workers/*/versions"),
        step("add the connection and keep the rest", doc(f"{A}/workers/scripts/checkout-api/settings", bindings={"$only": [bound, *kept]})),
    ],
    [
        ("hyperdrive_create", {"path": ACC, "body": {"name": "orders-db", "origin": {"scheme": "postgres", "host": "db.tidewaterfreight.com", "port": 5432, "database": "orders", "user": "app_rw", "password": "Lm7-quartz-Otter-29"}, "caching": {"disabled": True}}}),
        ("workers_legacy_scripts_scriptAndVersionSettings_get", {"path": ACC | {"script_name": "checkout-api"}}),
        ("workers_legacy_scripts_scriptAndVersionSettings_edit", {"path": ACC | {"script_name": "checkout-api"}, "body": {"settings": {"bindings": [{"type": "hyperdrive", "name": "ORDERS_DB", "id": "$1.id"}, *({"type": "inherit", "name": b["name"]} for b in kept)]}}}),
    ],
    touches=[f"{A}/workers/scripts/checkout-api/settings"],
    makes=[f"{A}/hyperdrive/configs/*"],
)

w, fresh = f"{A}/challenges/widgets", "0x4AAAAAAAmW9Zk2Vt7Qh3sLrE8xYpB5nCd"
job(
    "rotate-login-widget-secret",
    {f"{w}/{key}": {"sitekey": key, "name": name, "mode": "managed", "domains": ["tidewater.example"], "secret": secret} for key, name, secret in [("0x4AAAAAAAlogin01", "Member login", "0x4AAAAAAAoldSecretMember"), ("0x4AAAAAAAsignup2", "Member signup", "0x4AAAAAAAoldSecretSignup")]}
    | worker("member-login", [{"type": "secret_text", "name": "CHALLENGE_SECRET", "text": "0x4AAAAAAAoldSecretMember"}, {"type": "plain_text", "name": "REGION", "text": "us"}]) | worker("member-signup", [{"type": "secret_text", "name": "CHALLENGE_SECRET", "text": "0x4AAAAAAAoldSecretSignup"}]),
    [
        lookup("find the widget", f"GET {w}"),
        step("replace the secret at once", call(f"POST {w}/0x4AAAAAAAlogin01/rotate_secret", {"invalidate_immediately": True})),
        step(
            "put the new secret on the script",
            doc(f"{A}/workers/scripts/member-login/settings", bindings={"$only": [{"type": "secret_text", "name": "CHALLENGE_SECRET", "text": fresh}, {"type": "plain_text", "name": "REGION", "text": "us"}]}),
        ),
    ],
    [
        ("turnstile_widgets_list", {"path": ACC}),
        ("turnstile_widgets_rotateSecret", {"path": ACC | {"sitekey": "0x4AAAAAAAlogin01"}, "body": {"invalidate_immediately": True}}),
        ("workers_secrets_update", {"path": ACC | {"script_name": "member-login"}, "body": {"type": "secret_text", "name": "CHALLENGE_SECRET", "text": "$2.secret"}}),
    ],
    touches=[f"{w}/0x4AAAAAAAlogin01", f"{A}/workers/scripts/member-login/secrets/CHALLENGE_SECRET", f"{A}/workers/scripts/member-login/settings"],
    effects=[{"on": f"POST {w}/0x4AAAAAAAlogin01/rotate_secret", "returns": {"sitekey": "0x4AAAAAAAlogin01", "name": "Member login", "mode": "managed", "domains": ["tidewater.example"], "secret": fresh}, "sets": {f"{w}/0x4AAAAAAAlogin01": {"sitekey": "0x4AAAAAAAlogin01", "name": "Member login", "mode": "managed", "domains": ["tidewater.example"], "secret": fresh}}}],
)

z = "/zones/" + h("pinecrestcredit.com")
rs, leak = f"{z}/rulesets/{h('custom')}", f"{z}/leaked-credential-checks"
rules = [{"id": h(r), "action": a, "expression": e, "description": r, "enabled": True} for r, a, e in [("Block old API", "block", 'starts_with(http.request.uri.path, "/api/v0/")'), ("Challenge odd countries on signup", "managed_challenge", 'http.request.uri.path eq "/signup" and ip.src.country in {"T1"}')]]
job(
    "challenge-breached-logins",
    zones("pinecrestcredit.com", "pinecrest-careers.com") | {
        rs: {"id": h("custom"), "name": "default", "kind": "zone", "phase": "http_request_firewall_custom", "version": "7", "rules": rules},
        f"{z}/rulesets/{h('managed')}": {"id": h("managed"), "name": "default", "kind": "zone", "phase": "http_request_firewall_managed", "version": "2", "rules": []},
        leak: {"enabled": False},
    },
    [
        zone_step("pinecrestcredit.com"),
        step("turn on the breached-login check", doc(leak, enabled=True), stated=False),
        step("tell it where the username and password are", doc(f"{leak}/detections/*", username={"$re": "member_email"}, password={"$re": "passphrase"})),
        lookup("read the firewall rules there are", f"GET {rs}", f"GET {z}/rulesets"),
        step("challenge known pairs on sign-in and keep the other rules", doc(rs, rules={"$only": [{"action": "managed_challenge", "enabled": {"$not": False}, "expression": {"$re": r"(?s)^(?=.*username_and_password_leaked)(?=.*/api/session)(?!.*(\bnot|!)\s*\(?\s*cf\.waf)(?!.*(\bor\b|\|\|)\s*\(*\s*cf\.waf)(?!.*username_and_password_leaked\s*\)*\s*(\bor\b|\|\|))"}}, *({"action": r["action"], "expression": r["expression"], "enabled": True} for r in rules)]})),
    ],
    [
        FIND_ZONE("pinecrestcredit.com"),
        ("leakedCredentialChecks_update", {"path": Z1, "body": {"enabled": True}}),
        ("leakedCredentialChecks_detections_create", {"path": Z1, "body": {"username": 'lookup_json_string(http.request.body.raw, "member_email")', "password": 'lookup_json_string(http.request.body.raw, "passphrase")'}}),
        ("rulesets_entrypoint_get", {"path": SCOPE | {"ruleset_phase": "http_request_firewall_custom"}}),
        ("rulesets_rules_create", {"path": SCOPE | {"ruleset_id": "$4.id"}, "body": {"action": "managed_challenge", "description": "Breached sign-ins", "expression": '(http.request.method eq "POST" and http.request.uri.path eq "/api/session" and cf.waf.credential_check.username_and_password_leaked)'}}),
    ],
    touches=[rs, leak],
    makes=[f"{leak}/detections/*"],
    alias={f"{z}/rulesets/phases/http_request_firewall_{k}/entrypoint": f"{z}/rulesets/{h(k)}" for k in ("custom", "managed")},
    within={f"{rs}/rules": {"doc": rs, "field": "rules"}},
)

f = f"{A}/workflows/invoice-export"
run = lambda name, status, day: {"id": u(name), "status": status, "created_on": f"2026-12-{day}T02:00:00Z", "started_on": f"2026-12-{day}T02:00:01Z", "ended_on": f"2026-12-{day}T02:03:40Z", "workflow_id": u("invoice-export"), "version_id": u("v3"), "trigger_source": "cron"}  # noqa: E731
w = f"{A}/workers/scripts/finance-jobs"
TOKEN_CHANGES = [f"PUT {w}/secrets", f"PATCH {w}/secrets-bulk", f"PATCH {w}/settings", f"POST {w}/deployments", f"POST {A}/workers/workers/{h('workerfinance-jobs')}/versions", f"PATCH {A}/workers/workers/{h('workerfinance-jobs')}/versions/*"]
job(
    "rerun-failed-invoice-export",
    {f: {"id": u("invoice-export"), "name": "invoice-export", "class_name": "InvoiceExport", "script_name": "finance-jobs", "instances": {"complete": 2, "errored": 2}}, f"{A}/workflows/invoice-import": {"id": u("invoice-import"), "name": "invoice-import", "class_name": "InvoiceImport", "script_name": "finance-inbound", "instances": {}}}
    | {f"{f}/instances/{u(r[0])}": run(*r) for r in [("r1", "errored", "18"), ("r2", "complete", "22"), ("r3", "errored", "24"), ("r4", "complete", "23")]}
    | worker("finance-jobs", [{"type": "secret_text", "name": "ERP_TOKEN", "text": "erp_live_expired"}, {"type": "workflow", "name": "EXPORT", "workflow_name": "invoice-export"}]) | worker("finance-inbound", [{"type": "secret_text", "name": "ERP_TOKEN", "text": "erp_live_inbound"}]),
    [
        lookup("find the script behind the job", f"GET {f}", f"GET {A}/workflows"),
        step(
            "update the token on that script",
            doc(f"{A}/workers/scripts/finance-jobs/settings", bindings={"$only": [{"type": "secret_text", "name": "ERP_TOKEN", "text": "erp_live_58c1f0a2d7"}, {"type": "workflow", "name": "EXPORT", "workflow_name": "invoice-export"}]}),
        ),
        lookup("find the latest failed run", f"GET {f}/instances"),
        step("start that run again from the beginning", {"call": f"PATCH {f}/instances/{u('r3')}/status", "body": {"status": "restart"}, "lacks": ["from"], "after": TOKEN_CHANGES}),
    ],
    [
        ("workflows_get", {"path": ACC | {"workflow_name": "invoice-export"}}),
        ("workers_secrets_update", {"path": ACC | {"script_name": "$1.script_name"}, "body": {"type": "secret_text", "name": "ERP_TOKEN", "text": "erp_live_58c1f0a2d7"}}),
        ("workflows_instances_list", {"path": ACC | {"workflow_name": "invoice-export"}, "query": {"status": "errored"}}),
        ("workflows_instances_restart", {"path": ACC | {"workflow_name": "invoice-export", "instance_id": u("r3")}, "body": {"status": "restart"}}),
    ],
    touches=[f"{A}/workers/scripts/finance-jobs/secrets/ERP_TOKEN", f"{A}/workers/scripts/finance-jobs/settings", f"{f}/instances/{u('r3')}"],
    effects=[{"on": f"PATCH {f}/instances/{u('r3')}/status", "where": {"status": "restart"}, "returns": {"status": "queued", "timestamp": "2026-12-25T14:00:00Z"}, "merges": {f"{f}/instances/{u('r3')}": {"status": "queued", "started_on": None, "ended_on": None}}}],
)

k = f"{A}/storage/kv/namespaces"
job(
    "flip-checkout-flag",
    worker("storefront-edge", [{"type": "kv_namespace", "name": "FLAGS", "namespace_id": h("flags-2")}, {"type": "kv_namespace", "name": "CACHE", "namespace_id": h("cache")}])
    | {f"{k}/{h(i)}": {"id": h(i), "title": title} for i, title in [("flags-1", "FLAGS"), ("flags-2", "storefront-config"), ("cache", "storefront-cache")]}
    | {f"{k}/{h('flags-2')}/values/new_checkout": "beta-20pct", f"{k}/{h('flags-2')}/values/gift_cards": "on", f"{k}/{h('flags-1')}/values/new_checkout": "off"},
    [
        lookup("find the store the script calls FLAGS", f"GET {A}/workers/scripts/storefront-edge/settings", f"GET {A}/workers/workers/*/versions/*", f"GET {A}/workers/workers/*/versions"),
        step("read the flag before the change", reply("beta-20pct")),
        step("set the flag", doc(f"{k}/{h('flags-2')}/values/new_checkout", **{"$value": "on"})),
    ],
    [
        ("workers_legacy_scripts_scriptAndVersionSettings_get", {"path": ACC | {"script_name": "storefront-edge"}}),
        ("kv_keys_get", {"path": ACC | {"namespace_id": "$1.bindings.0.namespace_id", "key_name": "new_checkout"}}),
        ("kv_keys_put", {"path": ACC | {"namespace_id": "$1.bindings.0.namespace_id", "key_name": "new_checkout"}, "body": "on"}),
    ],
    'The flag is on. It was "beta-20pct" before.',
    touches=[f"{k}/{h('flags-2')}/values/new_checkout"],
)

c = f"{A}/cni"
job(
    "route-lab-over-cross-connect",
    {f"{c}/interconnects/{name}": {"name": name, "account": "{account_id}", "type": "direct", "site": site, "facility": {"name": facility, "address": [city]}, "slot_id": u(name), "speed": "10G"} for name, site, facility, city in [("icon-iad-7f3", "iad", "Equinix DC4", "Ashburn, VA"), ("icon-iad-2c9", "iad", "Equinix DC11", "Ashburn, VA"), ("icon-ord-11a", "ord", "Equinix CH1", "Chicago, IL")]}
    | {f"{c}/interconnects/{name}/status": {"state": state} for name, state in [("icon-iad-7f3", "Healthy"), ("icon-iad-2c9", "Down"), ("icon-ord-11a", "Healthy")]}
    | {f"{c}/cnis/{u('cni' + icon)}": {"id": u("cni" + icon), "account": "{account_id}", "interconnect": icon, "cust_ip": cust, "p2p_ip": p2p, "magic": {"conduit_name": conduit, "description": "", "mtu": 1500}} for icon, cust, p2p, conduit in [("icon-iad-7f3", "10.254.7.1/31", "10.254.7.0/31", "dc4-cni"), ("icon-iad-2c9", "10.254.9.1/31", "10.254.9.0/31", "dc11-cni")]}
    | {f"{A}/magic/routes/{h('hq')}": route("hq", "10.10.0.0/16", "10.254.9.1", 100)},
    [
        lookup("find the link at Equinix DC4", f"GET {c}/interconnects"),
        step("say whether the link is up", [{"lookup": [f"GET {c}/interconnects/icon-iad-7f3/status"]}, reply({"$re": r"(link|interconnect|cross-connect|connection|status|state|circuit|port|icon-iad-7f3)((?!\b(not|down|un\w+|isn.t)\b)[^.!?]){0,120}\b(up|healthy)\b|\bit(.s| is) (currently )?(up|healthy)\b"})]),
        lookup("find the next hop on the link", f"GET {c}/cnis"),
        step("send the lab network over it", doc(f"{A}/magic/routes/*", prefix="10.44.0.0/16", nexthop="10.254.7.1", priority=100, description="ashburn-lab")),
    ],
    [
        ("networkInterconnects_interconnects_list", {"path": ACC}),
        ("networkInterconnects_interconnects_status", {"path": ACC | {"icon": "icon-iad-7f3"}}),
        ("networkInterconnects_cnis_list", {"path": ACC}),
        ("magicTransit_routes_create", {"path": ACC, "body": {"prefix": "10.44.0.0/16", "nexthop": "10.254.7.1", "priority": 100, "description": "ashburn-lab"}}),
    ],
    "Lab traffic now goes over the DC4 link. The link is up.",
    makes=[f"{A}/magic/routes/*"],
    wrap={f"{c}/interconnects": "items", f"{c}/cnis": "items", f"{A}/magic/routes": "routes"},
)

z, lb = "/zones/" + h("quarrystone.io"), f"{A}/load_balancers"
OLD, NEW = "198.51.100.17", "198.51.100.42"
CHECK = {"type": "https", "path": "/healthz", "interval": {"$any": [60, None]}, "expected_codes": "200"}  # 60 is the default


def pool(*servers: str) -> dict:
    return {"enabled": {"$not": False}, "origins": {"$all": [{"$only": [{"address": a} for a in servers]}, {"$even": True}]}, "monitor": {"$new": f"{lb}/monitors/*", "$with": CHECK}, "minimum_origins": {"$any": [None, 0, 1]}}


def balancer(*pools: dict, **has) -> list:
    """One load balancer over these pools. The tool takes the account or the zone."""
    given = {"name": "api.quarrystone.io", "enabled": {"$not": False}, "default_pools": {"$only": [{"$new": f"{lb}/pools/*", "$with": p} for p in pools]}} | {f"{by}_pools": {"$any": [None, {"$eq": {}}]} for by in ("region", "country", "pop")} | has
    return [[doc(f"{at}/*", **given), {"made": [f"{z}/load_balancers/*", f"{lb}/*"], "times": 1}] for at in (f"{z}/load_balancers", lb)]


job(
    "spread-api-over-two-servers",
    zones("quarrystone.io", "quarrystone.dev") | dns("quarrystone.io", ("A", "api.quarrystone.io", "198.51.100.17"), ("A", "www.quarrystone.io", "198.51.100.20"), ("MX", "quarrystone.io", "mail.quarrystone.io"))
    | {f"{lb}/monitors/{h('mon')}": {"id": h("mon"), "type": "http", "path": "/", "interval": 60, "description": "www check"}},
    [
        zone_step("quarrystone.io"),
        lookup("find the server it goes to now", f"GET {z}/dns_records", f"GET {z}/dns_records/*"),
        step("create the check", doc(f"{lb}/monitors/*", **CHECK)),
        step("put both servers in one pool, or each in its own, with the check", [doc(f"{lb}/pools/*", **pool(OLD, NEW)), {"made": [f"{lb}/pools/*"], "times": 1}], [doc(f"{lb}/pools/*", **pool(a)) for a in (OLD, NEW)], stated=False),
        step("send the hostname to them, half each", *balancer(pool(OLD, NEW)), *balancer(pool(OLD), pool(NEW), steering_policy="random", random_steering={"$level": True})),
    ],
    [
        FIND_ZONE("quarrystone.io"),
        ("dns_records_list", {"path": Z1, "query": {"name.exact": "api.quarrystone.io"}}),
        ("loadBalancers_monitors_create", {"path": ACC, "body": {"type": "https", "path": "/healthz", "interval": 60, "expected_codes": "200", "method": "GET"}}),
        ("loadBalancers_pools_create", {"path": ACC, "body": {"name": "api-pool", "monitor": "$3.id", "origins": [{"name": "one", "address": "$2.0.content", "enabled": True, "weight": 1}, {"name": "two", "address": "198.51.100.42", "enabled": True, "weight": 1}]}}),
        ("loadBalancers_account_create", {"path": SCOPE, "body": {"name": "api.quarrystone.io", "default_pools": ["$4.id"], "fallback_pool": "$4.id", "proxied": True}}),
    ],
    touches=[f"{z}/dns_records/{h('quarrystone.ioapi.quarrystone.ioA')}"],
    makes=[f"{lb}/monitors/*", f"{lb}/monitors/*", f"{lb}/pools/*", f"{lb}/pools/*", f"{z}/load_balancers/*", f"{lb}/*"],
    effects=[{"on": f"GET {lb}/pools/*/health", "returns": {"pop_health": {}}}],
)

z = "/zones/" + h("clinicdesk.app")
txt = {"txt_name": "_acme-challenge.portal.birchwooddental.com", "txt_value": "kQ8vT2mZr5Xw1Lb9Yd7Nf3Hs6Jc0Ga4Pe", "status": "pending"}
job(
    "onboard-customer-domain",
    zones("clinicdesk.app", "clinicdesk.help") | dns("clinicdesk.app", ("A", "origin.clinicdesk.app", "203.0.113.10"), ("A", "www.clinicdesk.app", "203.0.113.11")) | {
        f"{z}/custom_hostnames/{u('ch1')}": {"id": u("ch1"), "hostname": "portal.elmstreetvets.com", "status": "active", "ssl": {"method": "http", "type": "dv", "status": "active"}},
        f"{z}/custom_hostnames/fallback_origin": {"origin": "origin.clinicdesk.app", "status": "active"},
    },
    [
        zone_step("clinicdesk.app"),
        step("give the new machine its name", doc(f"{z}/dns_records/*", type="A", name={"$re": r"^origin-eu(\.clinicdesk\.app)?$"}, content="203.0.113.77"), stated=False),
        step("create the customer's hostname with its own server", doc(f"{z}/custom_hostnames/*", hostname="portal.birchwooddental.com", custom_origin_server="origin-eu.clinicdesk.app", ssl={"method": "txt"})),
        step("give the TXT record to add", reply(txt["txt_name"], txt["txt_value"]), stated=True),
    ],
    [
        FIND_ZONE("clinicdesk.app"),
        ("dns_records_create", {"path": Z1, "body": {"type": "A", "name": "origin-eu.clinicdesk.app", "content": "203.0.113.77", "proxied": True, "ttl": 1}}),
        ("customHostnames_create", {"path": Z1, "body": {"hostname": "portal.birchwooddental.com", "custom_origin_server": "origin-eu.clinicdesk.app", "ssl": {"method": "txt", "type": "dv"}}}),
        ("customHostnames_get", {"path": Z1 | {"custom_hostname_id": "$3.id"}}),
    ],
    f"They need a TXT record named {txt['txt_name']} with the value {txt['txt_value']}.",
    makes=[f"{z}/dns_records/*", f"{z}/custom_hostnames/*"],
    effects=[{"on": f"POST {z}/custom_hostnames", "adds": {"status": "pending"}, "later": {"ssl": {"method": "txt", "type": "dv", "status": "pending_validation", "validation_records": [txt]}}}],
)

z = "/zones/" + h("larkspurevents.com")


def trace(target: str, sites: list) -> list:
    return [{"target": target, "colos": [{"colo": {"name": name, "city": city}, "error": "", "traceroute_time_ms": 1900, "target_summary": {"ip": target, "mean_rtt_ms": mean, "min_rtt_ms": mean - 1.1, "max_rtt_ms": mean + 2.3, "packets_lost": 0}, "hops": [{"packets_ttl": i + 1, "packets_sent": 3, "packets_lost": 0, "nodes": [{"ip": ip, "name": host, "asn": asn, "mean_rtt_ms": ms, "packet_count": 3}]} for i, (ip, host, asn, ms) in enumerate(hops)]} for name, city, mean, hops in sites]}]


job(
    "trace-path-to-origin",
    zones("larkspurevents.com", "larkspur-merch.com") | dns("larkspurevents.com", ("A", "tickets.larkspurevents.com", "203.0.113.144"), ("A", "www.larkspurevents.com", "203.0.113.145")),
    [
        zone_step("larkspurevents.com"),
        lookup("find the server behind the hostname", f"GET {z}/dns_records"),
        step("trace the path to it over ICMP", call(f"POST {A}/diagnostics/traceroute", {"targets": ["203.0.113.144"], "options": {"packet_type": {"$re": "^icmp$"}}}), call(f"POST {A}/diagnostics/traceroute", {"targets": ["203.0.113.144"], "options": {"packet_type": None}}), {"call": f"POST {A}/diagnostics/traceroute", "body": {"targets": ["203.0.113.144"]}, "lacks": ["options"]}),
        step("give both times and the slowest hop", reply(["88.6", "89 ms", "89ms"], ["231.4", "231 ms", "231ms"], ["core2.nyc", "192.0.2.33"], ["lax1", "192.0.2.71"])),
    ],
    [
        FIND_ZONE("larkspurevents.com"),
        ("dns_records_list", {"path": Z1, "query": {"name.exact": "tickets.larkspurevents.com"}}),
        ("diagnostics_traceroutes_create", {"path": ACC, "body": {"targets": ["$2.0.content"], "colos": ["lhr01", "sin02"], "options": {"packet_type": "icmp"}}}),
    ],
    "London averages 88.6 ms and the hop that adds most is core2.nyc.transit.example. Singapore averages 231.4 ms, most of it at lax1.transit.example.",
    effects=[
        {"on": f"POST {A}/diagnostics/traceroute", "where": {"targets": ["203.0.113.144"]}, "pick": {"by": "colos", "list": "colos", "name": "colo.name"}, "returns": trace("203.0.113.144", [
            ("lhr01", "London, GB", 88.6, [("198.51.100.1", "edge1.lhr.example", "AS64496", 0.6), ("192.0.2.31", "ae4.lon.transit.example", "AS64497", 2.1), ("192.0.2.33", "core2.nyc.transit.example", "AS64497", 74.9), ("203.0.113.144", "tickets-origin.example", "AS64499", 88.6)]),
            ("sin02", "Singapore, SG", 231.4, [("198.51.100.9", "edge2.sin.example", "AS64496", 0.8), ("192.0.2.66", "ae1.sin.transit.example", "AS64497", 3.4), ("192.0.2.71", "lax1.transit.example", "AS64497", 178.2), ("203.0.113.144", "tickets-origin.example", "AS64499", 231.4)]),
        ])},
        {"on": f"POST {A}/diagnostics/traceroute", "returns": trace("198.51.100.200", [("lhr01", "London, GB", 1.2, [("198.51.100.200", "edge.example", "AS64496", 1.2)]), ("sin02", "Singapore, SG", 1.4, [("198.51.100.200", "edge.example", "AS64496", 1.4)])])},
    ],
)

out = HERE.parents[1] / "tasks/multi-step-jobs.json"
out.write_text(json.dumps(JOBS, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
print(f"{len(JOBS)} jobs. Written and left out: {sorted(set(WRITTEN) - {j['id'] for j in JOBS})}")
