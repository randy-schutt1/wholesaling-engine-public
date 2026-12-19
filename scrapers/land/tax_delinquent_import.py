"""Manual CSV import for PBC's published delinquent-tax list.

Research finding (2026-06-30): pbctax.gov's "View list" link goes to a PageSuite
viewer (a digital-flipbook/scanned-document platform) -- very likely PBC's
statutorily-required published legal notice, not a structured CSV/API. So v1 is a
manual import: someone (the user, a VA, or a future OCR pass) transcribes the
published list into a CSV, and this module loads it. Works for BOTH verticals --
tax_delinquent is a signal key in both config/scoring.yaml and scoring_land.yaml.

Expected CSV columns (best-effort guess pending a real sample file -- adjust
COLUMN_ALIASES below once one is in hand): parcel_id (or 'PCN'/'Parcel ID'/'PARID'),
owner (optional), amount (or 'Amount Due'/'Face Value'/'Amount'), certificate_number
(optional, or 'Cert #'/'Certificate No').
"""
from __future__ import annotations

import argparse
import csv

from pipeline.db import connect, upsert_property, add_signal

COLUMN_ALIASES = {
    "parcel_id": ("parcel_id", "pcn", "parcel id", "parid", "parcel"),
    "amount": ("amount", "amount due", "face value", "tax amount", "delinquent amount"),
    "certificate_number": ("certificate_number", "cert #", "certificate no", "cert no", "certificate number"),
    "owner": ("owner", "owner name"),
}


def _find_column(fieldnames: list[str], aliases: tuple[str, ...]) -> str | None:
    lower_map = {f.lower().strip(): f for f in fieldnames}
    for alias in aliases:
        if alias in lower_map:
            return lower_map[alias]
    return None


def import_csv(csv_path: str, db_path: str | None = None) -> dict:
    conn = connect(db_path)
    stats = {"rows": 0, "matched": 0, "stubbed": 0, "skipped": 0}

    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError(f"No header row found in {csv_path}")
        cols = {key: _find_column(reader.fieldnames, aliases)
                for key, aliases in COLUMN_ALIASES.items()}
        if not cols["parcel_id"]:
            raise ValueError(
                f"Could not find a parcel ID column in {csv_path}. "
                f"Found columns: {reader.fieldnames}. Update COLUMN_ALIASES if the "
                f"real PBC export uses a different header."
            )

        for row in reader:
            stats["rows"] += 1
            pcn = (row.get(cols["parcel_id"]) or "").strip()
            if not pcn:
                stats["skipped"] += 1
                continue

            amount = None
            if cols["amount"]:
                raw = (row.get(cols["amount"]) or "").replace("$", "").replace(",", "").strip()
                try:
                    amount = float(raw) if raw else None
                except ValueError:
                    amount = None

            cert = row.get(cols["certificate_number"]) if cols["certificate_number"] else None
            existing = conn.execute(
                "SELECT parcel_id FROM properties WHERE parcel_id=?", (pcn,)
            ).fetchone()

            if existing:
                if amount is not None:
                    conn.execute(
                        "UPDATE properties SET tax_delinquent_amount=?, updated_at=datetime('now') "
                        "WHERE parcel_id=?", (amount, pcn),
                    )
                stats["matched"] += 1
            else:
                # Parcel not loaded by a backbone scraper yet -- stub it so the signal
                # isn't lost; the next ArcGIS pull backfills the rest via upsert.
                upsert_property(conn, {
                    "parcel_id": pcn, "tax_delinquent_amount": amount,
                    "source": "pbc_tax_collector_csv",
                })
                stats["stubbed"] += 1

            detail = f"${amount:,.0f}" if amount else ""
            if cert:
                detail += f" cert#{cert.strip()}"
            add_signal(conn, pcn, "tax_delinquent", detail=detail.strip() or None,
                      source="pbc_tax_collector_csv")

    conn.commit()
    conn.close()
    return stats


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Import PBC delinquent-tax CSV.")
    ap.add_argument("csv_path")
    args = ap.parse_args()
    stats = import_csv(args.csv_path)
    print(f"rows={stats['rows']} matched={stats['matched']} "
          f"stubbed_new={stats['stubbed']} skipped={stats['skipped']}")
