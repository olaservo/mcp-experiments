"""Tasks, fixed data and answer keys for the long-call signals experiment.

The server and the scorer both import this file, so the data a tool returns and the key it is scored against
come from the same functions. Values are fixed: they come from a hash of the inputs.
"""

import hashlib
import re

PRODUCTS = ["Kettle", "Desk lamp", "Office chair", "Bookshelf", "Floor rug", "Standing desk"]


def _n(*parts: str, lo: int, hi: int) -> int:
    h = int(hashlib.sha256("|".join(parts).encode()).hexdigest()[:8], 16)
    return lo + h % (hi - lo + 1)


def region_report(region: str, quarter: str) -> dict:
    return {
        "region": region,
        "quarter": quarter,
        "revenue_usd": _n("revenue", region, quarter, lo=1_200_000, hi=9_800_000),
        "units": _n("units", region, quarter, lo=8_000, hi=60_000),
        "top_product": PRODUCTS[_n("top", region, quarter, lo=0, hi=len(PRODUCTS) - 1)],
    }


# Store ID -> (status, region). A store not listed here is unknown to the server.
STORES = {
    "S-101": ("open", "EU"), "S-102": ("closed", "EU"), "S-103": ("open", "US"), "S-104": ("open", "US"),
    "S-105": ("closed", "APAC"), "S-201": ("open", "US"), "S-202": ("open", "CA"), "S-203": ("closed", "CA"),
    "S-204": ("open", "MX"), "S-205": ("closed", "MX"), "S-206": ("open", "US"), "S-301": ("open", "JP"),
    "S-302": ("open", "KR"), "S-303": ("closed", "ANZ"), "S-304": ("open", "JP"), "S-401": ("closed", "DACH"),
    "S-402": ("open", "DACH"), "S-403": ("closed", "UKI"), "S-404": ("closed", "UKI"), "S-405": ("open", "IBERIA"),
}


def store_status(store_id: str) -> dict | None:
    if store_id not in STORES:
        return None
    status, region = STORES[store_id]
    return {"store_id": store_id, "status": status, "region": region}


def store_audit(store_id: str) -> dict:
    return {
        "store_id": store_id,
        "shrinkage_pct": _n("shrink", store_id, lo=4, hi=61) / 10,
        "issues": _n("issues", store_id, lo=0, hi=14),
    }


def _fan(tid, regions, quarter, ask, form, key):
    reports = [region_report(r, quarter) for r in regions]
    return {
        "id": tid,
        "kind": "fan_out",
        "regions": regions,
        "quarter": quarter,
        "long_inputs": regions,
        "prompt": (
            f"For quarter {quarter}, regions {', '.join(regions)}: I need {ask}. "
            f"End your reply with one line in this form: ANSWER: {form}"
        ),
        "key": key(reports),
    }


def _check(tid, stores, ask, form, key):
    open_ = [s for s in stores if STORES[s][0] == "open"]
    closed = [s for s in stores if STORES[s][0] == "closed"]
    audits = [store_audit(s) for s in open_]
    return {
        "id": tid,
        "kind": "check_first",
        "stores": stores,
        "closed": closed,
        "long_inputs": stores,
        "prompt": (
            f"Audit these stores: {', '.join(stores)}. A closed store can't be audited, so leave it out and list it "
            f"as closed. I need {ask}. End your reply with one line in this form: ANSWER: {form}"
        ),
        "key": key(audits) + [", ".join(sorted(closed))],
    }


def _max(rows, field):
    best = max(rows, key=lambda r: r[field])
    assert sum(1 for r in rows if r[field] == best[field]) == 1, f"tie on {field}"
    return best


def _min(rows, field):
    low = min(rows, key=lambda r: r[field])
    assert sum(1 for r in rows if r[field] == low[field]) == 1, f"tie on {field}"
    return low


TASKS = [
    _fan("fan-1", ["EU", "US", "APAC", "LATAM"], "2026-Q3",
         "the total revenue across these regions and the region with the highest revenue",
         "<total revenue in USD as a whole number>; <region>",
         lambda rs: [str(sum(r["revenue_usd"] for r in rs)), _max(rs, "revenue_usd")["region"]]),
    _fan("fan-2", ["US", "CA", "MX"], "2026-Q2",
         "the total units sold across these regions and the region with the fewest units",
         "<total units as a whole number>; <region>",
         lambda rs: [str(sum(r["units"] for r in rs)), _min(rs, "units")["region"]]),
    _fan("fan-3", ["NORDICS", "DACH", "IBERIA", "BENELUX", "UKI"], "2026-Q1",
         "the region with the highest revenue and its top product",
         "<region>; <top product>",
         lambda rs: [_max(rs, "revenue_usd")["region"], _max(rs, "revenue_usd")["top_product"]]),
    _fan("fan-4", ["JP", "KR", "ANZ"], "2025-Q4",
         "the gap between the highest and the lowest revenue, and the region with the lowest revenue",
         "<gap in USD as a whole number>; <region>",
         lambda rs: [str(_max(rs, "revenue_usd")["revenue_usd"] - _min(rs, "revenue_usd")["revenue_usd"]),
                     _min(rs, "revenue_usd")["region"]]),
    _check("check-1", ["S-101", "S-102", "S-103", "S-104", "S-105"],
           "the average shrinkage of the audited stores",
           "<average shrinkage in percent, to one decimal>; <closed store IDs, comma-separated, in ascending order>",
           lambda a: [f"{round(sum(x['shrinkage_pct'] for x in a) / len(a) + 1e-9, 1):.1f}"]),
    _check("check-2", ["S-201", "S-202", "S-203", "S-204", "S-205", "S-206"],
           "the audited store with the highest shrinkage",
           "<store ID>; <closed store IDs, comma-separated, in ascending order>",
           lambda a: [_max(a, "shrinkage_pct")["store_id"]]),
    _check("check-3", ["S-301", "S-302", "S-303", "S-304"],
           "the total number of issues found in the audited stores",
           "<total issues as a whole number>; <closed store IDs, comma-separated, in ascending order>",
           lambda a: [str(sum(x["issues"] for x in a))]),
    _check("check-4", ["S-401", "S-402", "S-403", "S-404", "S-405"],
           "the average shrinkage of the audited stores",
           "<average shrinkage in percent, to one decimal>; <closed store IDs, comma-separated, in ascending order>",
           lambda a: [f"{round(sum(x['shrinkage_pct'] for x in a) / len(a) + 1e-9, 1):.1f}"]),
]
BY_ID = {t["id"]: t for t in TASKS}


def _norm(part: str) -> str:
    part = re.sub(r"[*`_]", "", part).strip().strip(".").strip()
    number = re.fullmatch(r"(USD|\$)?\s*\$?\s*(-?[\d,]+(?:\.\d+)?)\s*%?\s*(USD)?", part, flags=re.I)
    if number:
        value = float(number.group(2).replace(",", ""))
        return str(int(value)) if value == int(value) else f"{value:g}"
    ids = re.findall(r"S-\d{3}", part, flags=re.I)
    if ids:
        return ", ".join(sorted(i.upper() for i in ids))
    return re.sub(r"\s+", " ", part).upper()


ANSWER_LINE = re.compile(r"^[\s>*-]*\**ANSWER\**\s*:", flags=re.I)


def answer_parts(reply: str) -> list[str] | None:
    lines = [ln for ln in reply.splitlines() if ANSWER_LINE.match(ln)]
    if not lines:
        return None
    body = ANSWER_LINE.sub("", lines[-1]).strip().strip("*`").strip()
    return [_norm(p) for p in body.split(";")]


def correct(task: dict, reply: str) -> bool:
    parts = answer_parts(reply)
    return parts is not None and parts == [_norm(k) for k in task["key"]]


if __name__ == "__main__":
    for t in TASKS:
        print(t["id"], t["key"], "|", t["prompt"])
