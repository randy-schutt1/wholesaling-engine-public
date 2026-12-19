"""PBC vacant-land backbone loader — same ArcGIS service as the house scraper
(scrapers/arcgis_backbone.py), INVERTED targeting: find vacant/unimproved parcels
instead of excluding them.

Verified live 2026-06 against Parcels_and_Property_Details_WebMercator/FeatureServer/0:
- PROPERTY_USE='VACANT' (not 'VACANT SFR RES', which is a red herring — 1 record) is
  the generic code for ordinary residential vacant lots. 12,488 county-wide.
- Sub-0.05-acre 'VACANT' records are almost all drainage/common-area/R-O-W slivers,
  not buildable lots -> an acreage floor is required, not just a value floor.
- Filtering to 0.05-2 acres, $1k-$80k market value returns 1,891 real candidate
  parcels, concentrated in legacy inland PBC subdivisions (Belle Glade, Riviera
  Beach, unincorporated county) -- the platted-subdivision pattern the domain thesis
  predicts. 404 of those stack owned-20-years-plus + out-of-state-owner.
- Zoning/road-access/utilities/flood-zone are NOT on this service (separate spatial
  layers requiring a geometry join) -- left as nullable manual-research fields here.

See STRATEGY.md, data-sources/palm-beach-county.md, and the land pivot plan for the
full domain rationale.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import statistics

from scrapers.arcgis_backbone import SERVICE, fetch, ENTITY_RE, _norm, _epoch_to_date  # noqa: F401
from pipeline.db import connect, upsert_property, upsert_owner, add_signal

LAND_FIELDS = ("PARID,OWNER_NAME1,OWNER_NAME2,SITE_ADDR_STR,MUNICIPALITY,PADDR1,PADDR2,"
               "PADDR3,STATE,ZIP1,SALE_DATE,PRICE,TOTAL_MARKET,LAND_MARKET,IMPRV_MRKT,"
               "ASSESSED_VAL,HMSTD_FLG,MONTHS_SINCE_SALE,PROPERTY_USE,ACRES,SUBDIV_NAME,"
               "LEGAL1")

# Verified live 2026-06 (see module docstring). Do NOT use 'VACANT SFR RES'.
TARGET_USE = "VACANT"
MIN_ACRES = 0.05          # screens out drainage/common-area/R-O-W slivers
MAX_ACRES = 5.0           # legacy-small-lot sweet spot; larger acreage is a different deal type
MIN_MARKET_VALUE = 500    # screens out $0/phantom records
MAX_MARKET_VALUE = 150_000  # keeps to the assignable legacy-lot band

OWNED_DECADES_MONTHS = 240  # 20 years — legacy lot owner threshold (vs. 10y for houses)


def map_record(a: dict):
    """ArcGIS attributes -> (property_row, owner_row, signal_keys). None if filtered out.

    Inverted vs. the house scraper's map_record: INCLUDES vacant land instead of
    excluding it.
    """
    use = (a.get("PROPERTY_USE") or "").strip().upper()
    acres = a.get("ACRES") or 0
    mv = a.get("TOTAL_MARKET") or 0
    imprv = a.get("IMPRV_MRKT") or 0

    if use != TARGET_USE:
        return None
    if not (MIN_ACRES <= acres <= MAX_ACRES):
        return None
    if not (MIN_MARKET_VALUE <= mv <= MAX_MARKET_VALUE):
        return None
    if imprv > 0:
        return None  # extra confirmation it's truly unimproved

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
    subdiv = a.get("SUBDIV_NAME")

    prop = {
        "parcel_id": pcn, "address": a.get("SITE_ADDR_STR"), "city": a.get("MUNICIPALITY"),
        "state": "FL", "zip": a.get("ZIP1"), "property_type": use,
        "market_value": mv, "assessed_value": a.get("ASSESSED_VAL"),
        "last_sale_date": _epoch_to_date(a.get("SALE_DATE")), "last_sale_price": a.get("PRICE"),
        "homestead": homestead, "source": "papa_arcgis_land",
        "source_updated_at": dt.date.today().isoformat(),
        "vertical": "land", "acres": acres, "subdivision_name": subdiv,
    }
    owner = {
        "parcel_id": pcn, "first_name": first, "last_name": last, "entity_name": entity,
        "mailing_address": a.get("PADDR1"), "mailing_city": None,
        "mailing_state": mail_state or None, "mailing_zip": a.get("ZIP1"),
        "owner_occupied": homestead, "absentee_owner": absentee,
        "out_of_state": out_of_state, "source": "papa_arcgis_land",
    }
    signals = []
    if absentee and not homestead:
        signals.append("absentee_owner")
    if out_of_state:
        signals.append("out_of_state_owner")
    if months >= OWNED_DECADES_MONTHS:
        signals.append("owned_decades_plus")
    if is_entity:
        signals.append("corporate_institutional")
    if subdiv:
        signals.append("legacy_platted_lot")
    return prop, owner, signals


def flag_multi_lot_owners(conn) -> int:
    """Post-process pass: owners (by mailing address, within vertical='land') holding
    2+ parcels get 'multiple_lots_same_owner' added on each of their parcels."""
    rows = conn.execute(
        "SELECT o.mailing_address, GROUP_CONCAT(o.parcel_id) pcns, COUNT(*) c "
        "FROM owners o JOIN properties p ON p.parcel_id = o.parcel_id "
        "WHERE p.vertical='land' AND o.mailing_address IS NOT NULL AND o.mailing_address != '' "
        "GROUP BY o.mailing_address HAVING c >= 2"
    ).fetchall()
    added = 0
    for row in rows:
        for pcn in row["pcns"].split(","):
            add_signal(conn, pcn, "multiple_lots_same_owner", source="derived_multi_lot")
            added += 1
    conn.commit()
    return added


def flag_below_subdivision_norm(conn) -> int:
    """Post-process pass: flag parcels whose market_value is well below the median
    for their subdivision (falling back to zip if the subdivision has <5 samples)."""
    added = 0
    subdivs = conn.execute(
        "SELECT subdivision_name, GROUP_CONCAT(parcel_id) pcns, GROUP_CONCAT(market_value) mvs "
        "FROM properties WHERE vertical='land' AND subdivision_name IS NOT NULL "
        "GROUP BY subdivision_name"
    ).fetchall()
    zip_fallback = {}
    for row in subdivs:
        pcns = row["pcns"].split(",")
        mvs = [float(v) for v in row["mvs"].split(",") if v not in (None, "", "None")]
        if len(mvs) < 5:
            for pcn in pcns:
                z = conn.execute("SELECT zip FROM properties WHERE parcel_id=?", (pcn,)).fetchone()
                if z and z[0]:
                    zip_fallback.setdefault(z[0], []).append(pcn)
            continue
        median = statistics.median(mvs)
        for pcn, mv_str in zip(pcns, row["mvs"].split(",")):
            if mv_str in (None, "", "None"):
                continue
            if float(mv_str) < median * 0.5:
                add_signal(conn, pcn, "low_value_relative_to_subdivision_norm",
                          source="derived_subdivision_norm")
                added += 1
    for zip_code, pcns in zip_fallback.items():
        mvs_rows = conn.execute(
            f"SELECT parcel_id, market_value FROM properties WHERE zip=? AND vertical='land'",
            (zip_code,),
        ).fetchall()
        mvs = [r["market_value"] for r in mvs_rows if r["market_value"]]
        if len(mvs) < 5:
            continue
        median = statistics.median(mvs)
        for r in mvs_rows:
            if r["market_value"] and r["market_value"] < median * 0.5:
                add_signal(conn, r["parcel_id"], "low_value_relative_to_subdivision_norm",
                          source="derived_zip_norm")
                added += 1
    conn.commit()
    return added


def load_land(where: str, max_records: int | None = None, db_path: str | None = None,
              delay: float = 1.0) -> dict:
    conn = connect(db_path)
    stats = {"fetched": 0, "loaded": 0, "skipped": 0, "signals": 0}
    for a in fetch(where, fields=LAND_FIELDS, max_records=max_records, delay=delay):
        stats["fetched"] += 1
        mapped = map_record(a)
        if mapped is None:
            stats["skipped"] += 1
            continue
        prop, owner, signals = mapped
        upsert_property(conn, prop)
        upsert_owner(conn, owner)
        for s in signals:
            add_signal(conn, prop["parcel_id"], s, source="papa_arcgis_land")
            stats["signals"] += 1
        stats["loaded"] += 1
    conn.commit()
    stats["multi_lot_flagged"] = flag_multi_lot_owners(conn)
    stats["below_norm_flagged"] = flag_below_subdivision_norm(conn)
    conn.close()
    return stats


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Load PBC vacant-land backbone into the DB.")
    ap.add_argument("--municipality", default=None,
                    help="municipality LIKE filter (e.g. 'BELLE GLADE'); omit for county-wide")
    ap.add_argument("--where", default=None, help="raw ArcGIS where clause (overrides --municipality)")
    ap.add_argument("--limit", type=int, default=500, help="max records to fetch")
    ap.add_argument("--delay", type=float, default=1.0)
    args = ap.parse_args()
    base = f"PROPERTY_USE='{TARGET_USE}'"
    if args.where:
        where = args.where
    elif args.municipality:
        where = f"{base} AND MUNICIPALITY LIKE '%{args.municipality}%'"
    else:
        where = base
    print(f"Loading land: where=\"{where}\" limit={args.limit}")
    stats = load_land(where, max_records=args.limit, delay=args.delay)
    print(f"  fetched={stats['fetched']} loaded={stats['loaded']} skipped={stats['skipped']} "
          f"signals_added={stats['signals']} multi_lot_flagged={stats['multi_lot_flagged']} "
          f"below_norm_flagged={stats['below_norm_flagged']}")
