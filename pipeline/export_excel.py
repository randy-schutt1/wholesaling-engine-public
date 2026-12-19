"""Regenerates an Excel workbook tracker from the SQLite database.

SQLite is the system of record; this is a generated VIEW, rewritten wholesale on
every run (not merged with manual edits) -- see STRATEGY.md / the land pivot plan.
Covers the full deal lifecycle so it works as an actual working tracker, not just a
lead dump: found -> researching -> offer_made -> under_contract -> assigned /
sold_by_other / dead / still_available (land) or the equivalent house vocabulary.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from pipeline.db import connect
from pipeline.contact_links import links_for_owner

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "exports" / "wholesaling_tracker.xlsx"

TIER_FILL = {
    "A": PatternFill("solid", fgColor="C6EFCE"),  # green
    "B": PatternFill("solid", fgColor="FFEB9C"),  # yellow
    "C": PatternFill("solid", fgColor="D9D9D9"),  # gray
    "D": PatternFill("solid", fgColor="F2F2F2"),  # light gray
}
HEADER_FONT = Font(bold=True, color="FFFFFF")
HEADER_FILL = PatternFill("solid", fgColor="404040")

LAND_COLUMNS = [
    ("found_date", "Found Date", 12), ("parcel_id", "Parcel ID", 20),
    ("address", "Address", 26), ("city", "City", 14), ("zip", "Zip", 8),
    ("owner", "Owner", 24), ("mailing_address", "Mailing Address", 26),
    ("research_link", "Research Link*", 40),
    ("acres", "Acres", 8), ("subdivision_name", "Subdivision", 22),
    ("zoning", "Zoning*", 10), ("road_access", "Road Access*", 12),
    ("utilities", "Utilities*", 12), ("flood_zone", "Flood Zone*", 10),
    ("lead_score", "Score", 7), ("lead_intensity", "Intensity", 9), ("tier", "Tier", 6),
    ("motivation_signals", "Signals", 40),
    ("tax_delinquent_amount", "Tax Delinquent $", 14),
    ("comp_price_per_acre", "Comp $/Acre", 12), ("arv_est", "ARV Est.", 12),
    ("mao_low", "MAO Low", 12), ("mao_high", "MAO High", 12),
    ("offer_amount", "Offer Made", 12), ("status", "Status", 16),
    ("contract_date", "Contract Date", 12), ("closed_or_assigned_date", "Closed/Assigned", 14),
    ("notes", "Notes", 30), ("source_updated_at", "Data As Of", 12),
]

HOUSE_COLUMNS = [
    ("found_date", "Found Date", 12), ("parcel_id", "Parcel ID", 20),
    ("address", "Address", 26), ("city", "City", 14),
    ("owner", "Owner", 24), ("research_link", "Research Link*", 40),
    ("beds", "Beds", 6), ("baths", "Baths", 6),
    ("sqft", "Sqft", 8), ("market_value", "Market Value", 13),
    ("lead_score", "Score", 7), ("lead_intensity", "Intensity", 9), ("tier", "Tier", 6),
    ("motivation_signals", "Signals", 40),
    ("arv_est", "ARV Est.", 12), ("repair_est", "Repair Est.", 12),
    ("mao_low", "MAO Low", 12), ("mao_high", "MAO High", 12),
    ("offer_amount", "Offer Made", 12), ("status", "Status", 16), ("notes", "Notes", 30),
]

LAND_QUERY = """
SELECT p.created_at, p.parcel_id, p.address, p.city, p.zip,
       COALESCE(o.entity_name, TRIM(COALESCE(o.last_name,'')||' '||COALESCE(o.first_name,''))) owner,
       o.mailing_address, o.first_name, o.last_name, o.entity_name,
       p.acres, p.subdivision_name, p.zoning, p.road_access,
       p.utilities, p.flood_zone, l.lead_score, l.lead_intensity, l.tier, l.motivation_signals,
       p.tax_delinquent_amount, l.comp_price_per_acre, l.arv_est, l.mao_low, l.mao_high,
       l.offer_amount, l.status, l.contract_date, l.closed_or_assigned_date, l.notes,
       p.source_updated_at
FROM leads l JOIN properties p ON p.parcel_id = l.parcel_id
LEFT JOIN owners o ON o.parcel_id = p.parcel_id
WHERE p.vertical = 'land' AND (? OR l.tier IN ('A','B','C'))
ORDER BY l.lead_intensity DESC, l.lead_score DESC
"""

HOUSE_QUERY = """
SELECT p.created_at, p.parcel_id, p.address, p.city,
       COALESCE(o.entity_name, TRIM(COALESCE(o.last_name,'')||' '||COALESCE(o.first_name,''))) owner,
       o.first_name, o.last_name, o.entity_name,
       p.beds, p.baths, p.sqft, p.market_value, l.lead_score, l.lead_intensity, l.tier, l.motivation_signals,
       l.arv_est, l.repair_est, l.mao_low, l.mao_high, l.offer_amount, l.status, l.notes
FROM leads l JOIN properties p ON p.parcel_id = l.parcel_id
LEFT JOIN owners o ON o.parcel_id = p.parcel_id
WHERE p.vertical = 'house' AND (? OR l.tier IN ('A','B','C'))
ORDER BY l.lead_intensity DESC, l.lead_score DESC
"""


def _write_sheet(wb, title: str, columns: list, rows: list) -> None:
    ws = wb.create_sheet(title)
    for i, (_, label, width) in enumerate(columns, start=1):
        cell = ws.cell(row=1, column=i, value=label)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        ws.column_dimensions[get_column_letter(i)].width = width
    ws.freeze_panes = "A2"

    for r_idx, row in enumerate(rows, start=2):
        for c_idx, (key, _, _) in enumerate(columns, start=1):
            ws.cell(row=r_idx, column=c_idx, value=row.get(key))
        if row.get("tier") in TIER_FILL:
            for c_idx in range(1, len(columns) + 1):
                ws.cell(row=r_idx, column=c_idx).fill = TIER_FILL[row["tier"]]


def _row_dict(columns_keys: list[str], raw_row) -> dict:
    d = dict(zip(columns_keys, raw_row))
    if "motivation_signals" in d and d["motivation_signals"]:
        try:
            d["motivation_signals"] = ", ".join(json.loads(d["motivation_signals"]))
        except (TypeError, ValueError):
            pass
    if "created_at" in d:
        d["found_date"] = (d.pop("created_at") or "")[:10]
    if "first_name" in d:  # owner fields present -> build a one-click research link
        links = links_for_owner(d.get("first_name"), d.get("last_name"),
                                d.get("entity_name"), d.get("city"))
        primary_key = "sunbiz_search" if d.get("entity_name") else "truepeoplesearch"
        d["research_link"] = links.get(primary_key)
    return d


def export(db_path: str | None = None, out_path: str | os.PathLike | None = None,
          include_all_tiers: bool = False) -> Path:
    conn = connect(db_path)
    out = Path(out_path or DEFAULT_OUT)
    out.parent.mkdir(parents=True, exist_ok=True)

    land_keys = ["created_at", "parcel_id", "address", "city", "zip", "owner",
                 "mailing_address", "first_name", "last_name", "entity_name",
                 "acres", "subdivision_name", "zoning", "road_access",
                 "utilities", "flood_zone", "lead_score", "lead_intensity", "tier", "motivation_signals",
                 "tax_delinquent_amount", "comp_price_per_acre", "arv_est", "mao_low",
                 "mao_high", "offer_amount", "status", "contract_date",
                 "closed_or_assigned_date", "notes", "source_updated_at"]
    house_keys = ["created_at", "parcel_id", "address", "city", "owner",
                  "first_name", "last_name", "entity_name", "beds", "baths",
                  "sqft", "market_value", "lead_score", "lead_intensity", "tier", "motivation_signals",
                  "arv_est", "repair_est", "mao_low", "mao_high", "offer_amount",
                  "status", "notes"]

    land_rows = [_row_dict(land_keys, r) for r in
                conn.execute(LAND_QUERY, (1 if include_all_tiers else 0,)).fetchall()]
    house_rows = [_row_dict(house_keys, r) for r in
                 conn.execute(HOUSE_QUERY, (1 if include_all_tiers else 0,)).fetchall()]

    counts = {}
    for vertical in ("land", "house"):
        rows = conn.execute(
            "SELECT tier, COUNT(*) FROM leads l JOIN properties p ON p.parcel_id=l.parcel_id "
            "WHERE p.vertical=? GROUP BY tier", (vertical,)
        ).fetchall()
        counts[vertical] = {t: c for t, c in rows}
    conn.close()

    wb = Workbook()
    wb.remove(wb.active)
    _write_sheet(wb, "Land", LAND_COLUMNS, land_rows)
    _write_sheet(wb, "House", HOUSE_COLUMNS, house_rows)

    summary = wb.create_sheet("Summary")
    summary.append(["Wholesaling Tracker Summary"])
    summary["A1"].font = Font(bold=True, size=14)
    summary.append([])
    summary.append(["Vertical", "A", "B", "C", "D"])
    for cell in summary[3]:
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
    for vertical in ("land", "house"):
        c = counts.get(vertical, {})
        summary.append([vertical.title(), c.get("A", 0), c.get("B", 0),
                        c.get("C", 0), c.get("D", 0)])
    for col, width in zip("ABCDE", (12, 8, 8, 8, 8)):
        summary.column_dimensions[col].width = width

    tmp = out.with_suffix(".tmp.xlsx")
    wb.save(tmp)
    os.replace(tmp, out)  # atomic
    return out


if __name__ == "__main__":
    path = export()
    print(f"Exported: {path}")
