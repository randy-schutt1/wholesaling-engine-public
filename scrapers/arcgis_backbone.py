"""PBC backbone loader — ArcGIS 'Parcels and Property Details' FeatureServer.

The free, queryable substrate for the whole engine: owner, mailing address, site
address, sale, value, homestead, tenure. From this alone we derive the *motivation*
signals (absentee, out-of-state, long-held, owner-occupied). The *money* signals
(equity/spread) and acute distress (foreclosure/code/tax) come from later layers.

No scraping, no captcha — public ArcGIS REST with pagination.
Service verified live 2026-06: 684k parcels countywide.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import time

import requests

from pipeline.db import connect, upsert_property, upsert_owner, add_signal

SERVICE = ("https://services1.arcgis.com/ZWOoUZbtaYePLlPw/arcgis/rest/services/"
           "Parcels_and_Property_Details_WebMercator/FeatureServer/0/query")

FIELDS = ("PARID,OWNER_NAME1,OWNER_NAME2,SITE_ADDR_STR,MUNICIPALITY,PADDR1,PADDR2,"
          "PADDR3,STATE,ZIP1,SALE_DATE,PRICE,TOTAL_MARKET,ASSESSED_VAL,HMSTD_FLG,"
          "YRBLT,MONTHS_SINCE_SALE,PROPERTY_USE")

ENTITY_RE = re.compile(r"\b(LLC|L\.L\.C|INC|CORP|CO|LTD|LP|L\.P|TRUST|TR|HOA|ASSN|"
                       r"ASSOCIATION|BANK|PROPERTIES|HOLDINGS|INVESTMENTS|ENTERPRISES|"
                       r"CITY OF|COUNTY|SCHOOL BOARD|SCHOOL DIST|STATE OF|DISTRICT|"
                       r"AUTHORITY|MUNICIPAL|GOVERNMENT|CHURCH|MINISTR)\b")
# Property-use strings to skip (not a sellable single home).
SKIP_USE_RE = re.compile(r"COMMON|BUFFER|R/W|RIGHT.?OF.?WAY|UTILITY|SUBMERGED|LAKE|"
                         r"CANAL|VACANT GOV|RIGHT OF WAY|RETENTION|EASEMENT", re.I)
MIN_MARKET_VALUE = 50_000  # filter junk/sliver parcels


def _norm(s: str | None) -> str:
    return re.sub(r"[^A-Z0-9 ]", "", (s or "").upper()).strip()


def _epoch_to_date(ms) -> str | None:
    if not ms:
        return None
    return dt.datetime.utcfromtimestamp(ms / 1000).date().isoformat()


def fetch(where: str, fields: str = FIELDS, page_size: int = 1000,
          max_records: int | None = None, delay: float = 1.0):
    """Paginate the FeatureServer, yielding attribute dicts."""
    ua = os.environ.get("SCRAPE_USER_AGENT", "wholesaling-research/1.0")
    offset, total = 0, 0
    while True:
        params = {
            "where": where, "outFields": fields, "returnGeometry": "false",
            "resultOffset": offset, "resultRecordCount": page_size,
            "orderByFields": "PARID", "f": "json",
        }
        r = requests.get(SERVICE, params=params, headers={"User-Agent": ua}, timeout=60)
        r.raise_for_status()
        feats = r.json().get("features", [])
        if not feats:
            break
        for ft in feats:
            yield ft["attributes"]
            total += 1
            if max_records and total >= max_records:
                return
        if len(feats) < page_size:
            break
        offset += page_size
        time.sleep(delay)


def map_record(a: dict):
    """ArcGIS attributes -> (property_row, owner_row, signal_keys). None if filtered out."""
    use = a.get("PROPERTY_USE") or ""
    mv = a.get("TOTAL_MARKET") or 0
    if SKIP_USE_RE.search(use) or mv < MIN_MARKET_VALUE:
        return None

    pcn = a["PARID"]
    owner_raw = (a.get("OWNER_NAME1") or "").strip()
    is_entity = bool(ENTITY_RE.search(owner_raw.upper()))
    first = last = entity = None
    if is_entity:
        entity = owner_raw
    else:
        parts = owner_raw.split()
        last = parts[0] if parts else None          # PBC format: LASTNAME FIRSTNAME
        first = " ".join(parts[1:]) if len(parts) > 1 else None

    site = _norm(a.get("SITE_ADDR_STR"))
    mail1 = _norm(a.get("PADDR1"))
    mail_state = (a.get("STATE") or "").strip().upper()
    homestead = 1 if (a.get("HMSTD_FLG") or "").upper() == "Y" else 0
    absentee = 1 if (mail1 and site and mail1 != site) else 0
    out_of_state = 1 if mail_state and mail_state not in ("FL", "") else 0
    months = a.get("MONTHS_SINCE_SALE") or 0

    prop = {
        "parcel_id": pcn, "address": a.get("SITE_ADDR_STR"), "city": a.get("MUNICIPALITY"),
        "state": "FL", "zip": a.get("ZIP1"), "property_type": use,
        "year_built": (a.get("YRBLT") or None), "market_value": mv,
        "assessed_value": a.get("ASSESSED_VAL"), "last_sale_date": _epoch_to_date(a.get("SALE_DATE")),
        "last_sale_price": a.get("PRICE"), "homestead": homestead,
        "source": "papa_arcgis", "source_updated_at": dt.date.today().isoformat(),
    }
    owner = {
        "parcel_id": pcn, "first_name": first, "last_name": last, "entity_name": entity,
        "mailing_address": a.get("PADDR1"), "mailing_city": None,
        "mailing_state": mail_state or None, "mailing_zip": a.get("ZIP1"),
        "owner_occupied": homestead, "absentee_owner": absentee,
        "out_of_state": out_of_state, "source": "papa_arcgis",
    }
    signals = []
    if absentee and not homestead:
        signals.append("absentee_owner")
    if out_of_state:
        signals.append("out_of_state_owner")
    if months >= 120:
        signals.append("owned_10y_plus")
    if is_entity:
        signals.append("corporate_institutional")  # disqualifier unless intentionally targeted
    return prop, owner, signals


def load(where: str, max_records: int | None = None, db_path: str | None = None,
         delay: float = 1.0) -> dict:
    conn = connect(db_path)
    stats = {"fetched": 0, "loaded": 0, "skipped": 0, "signals": 0}
    for a in fetch(where, max_records=max_records, delay=delay):
        stats["fetched"] += 1
        mapped = map_record(a)
        if mapped is None:
            stats["skipped"] += 1
            continue
        prop, owner, signals = mapped
        upsert_property(conn, prop)
        upsert_owner(conn, owner)
        for s in signals:
            add_signal(conn, prop["parcel_id"], s, source="papa_arcgis")
            stats["signals"] += 1
        stats["loaded"] += 1
    conn.commit()
    conn.close()
    return stats


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Load PBC parcel backbone into the DB.")
    ap.add_argument("--municipality", default="LAKE WORTH",
                    help="municipality LIKE filter (e.g. 'LAKE WORTH', 'BOYNTON BEACH')")
    ap.add_argument("--where", default=None, help="raw ArcGIS where clause (overrides --municipality)")
    ap.add_argument("--limit", type=int, default=500, help="max records to fetch")
    ap.add_argument("--delay", type=float, default=1.0)
    args = ap.parse_args()
    where = args.where or f"MUNICIPALITY LIKE '%{args.municipality}%'"
    print(f"Loading: where=\"{where}\" limit={args.limit}")
    stats = load(where, max_records=args.limit, delay=args.delay)
    print(f"  fetched={stats['fetched']} loaded={stats['loaded']} "
          f"skipped={stats['skipped']} signals_added={stats['signals']}")
