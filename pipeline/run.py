"""Daily pipeline orchestrator — the "bird dog."

Land vertical is fully wired: scrape -> score/underwrite -> Excel export. House-side
scraping/enrichment/GHL-push stages remain TODO (see STRATEGY.md Phase 2/3) — this
build pass proved out the land engine end-to-end in Palm Beach County per the land
pivot plan.

Runs nightly via launchd (see launchd/com.wholesaling.land-daily.plist) or on demand:
    ./start.sh
    python -m pipeline.run
"""
from __future__ import annotations

import os

from pipeline.db import connect, checkpoint
from scrapers.land.arcgis_land_backbone import load_land
from pipeline.estate_signal import flag_estate_owners
from pipeline.score_leads import score_all
from pipeline.export_excel import export as export_excel
from pipeline.digest import build_digest
from pipeline.ghl_client import send_digest_email

LAND_SCRAPE_LIMIT = int(os.environ.get("LAND_SCRAPE_LIMIT", 13000))
LAND_SCRAPE_DELAY = float(os.environ.get("SCRAPE_DELAY_SECONDS", 0.3))
DIGEST_EMAIL_TO = os.environ.get("DIGEST_EMAIL_TO")


def daily() -> None:
    print("=== Wholesaling daily pipeline ===")
    conn = connect()
    conn.close()
    print("[ok]   1. DB ready + migrated")

    print("[TODO] 2. House-side daily scrape (lis-pendens/code/tax deltas) — Phase 2/3")

    print(f"[ .. ] 3. Land backbone scrape (limit={LAND_SCRAPE_LIMIT})...")
    land_stats = load_land("PROPERTY_USE='VACANT'", max_records=LAND_SCRAPE_LIMIT,
                           delay=LAND_SCRAPE_DELAY)
    print(f"[ok]   3. Land scrape: fetched={land_stats['fetched']} "
          f"loaded={land_stats['loaded']} signals={land_stats['signals']} "
          f"multi_lot={land_stats['multi_lot_flagged']} "
          f"below_norm={land_stats['below_norm_flagged']}")

    print("[ .. ] 4. Estate/probate owner-name pattern flagging...")
    conn = connect()
    estate_count = flag_estate_owners(conn)
    conn.close()
    print(f"[ok]   4. Estate signal: {estate_count} parcels flagged probate_inherited")

    print("[ .. ] 5. Scoring + comps-based underwriting (both verticals)...")
    counts = score_all()
    print(f"[ok]   5. Scored: A={counts['A']} B={counts['B']} C={counts['C']} D={counts['D']}")

    print("[ .. ] 6. Excel export...")
    xlsx_path = export_excel()
    print(f"[ok]   6. Excel: {xlsx_path}")

    print("[TODO] 7. Contact enrichment on A-tier shortlist — see STRATEGY.md §12")
    print("[TODO] 8. Push qualified leads to GHL for outreach — see ghl_client (Phase 2/3)")

    conn = connect()
    checkpoint(conn)  # flush WAL -> main .db file before any process (e.g. git) reads it
    conn.close()
    print("[ok]   9. DB checkpointed")

    if DIGEST_EMAIL_TO and os.environ.get("GHL_API_KEY") and os.environ.get("GHL_LOCATION_ID"):
        print(f"[ .. ] 10. Sending daily digest to {DIGEST_EMAIL_TO}...")
        subject, html = build_digest()
        send_digest_email(DIGEST_EMAIL_TO, subject, html)
        print(f"[ok]   10. Digest sent: {subject}")
    else:
        print("[skip] 10. Digest email not sent — DIGEST_EMAIL_TO / GHL_API_KEY / "
              "GHL_LOCATION_ID not all set (expected for local dev runs without GHL configured)")

    print("=== done ===")


if __name__ == "__main__":
    daily()
