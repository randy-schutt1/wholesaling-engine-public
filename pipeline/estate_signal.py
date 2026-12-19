"""Detects estate/probate ownership from the 'EST' suffix pattern PBC's property
records use when a property is held by a deceased owner's estate -- e.g. the raw
county owner name "GREEN HENRY F EST" parses (via the existing LASTNAME-FIRSTNAME
convention) to last_name="GREEN", first_name="HENRY F EST".

Free, zero-infrastructure signal: no scraping, derived entirely from data the
backbone scrapers (scrapers/arcgis_backbone.py, scrapers/land/arcgis_land_backbone.py)
already pull nightly.

Why not scrape eCaseView (PBC's actual probate case search) for this instead: verified
2026-07 that eCaseView's post-guest-login search step requires a `RecaptchaToken` --
an explicit Google reCAPTCHA challenge, not just JS complexity. That's a deliberate
anti-automation control the Clerk's office put in place, not an incidental technical
obstacle -- defeating it (even via a real browser) isn't something this pipeline
attempts. This owner-name heuristic is the responsible free alternative: coarser
(catches "held by an estate" rather than "has an open probate case"), but zero
additional risk and immediately available.
"""
from __future__ import annotations

import re

from pipeline.db import add_signal

# Matches "EST" or "EST." as the trailing whitespace-delimited token only -- not a
# substring match, so "PRIEST"/"FOREST"/"BEST" (single-word names) never match.
ESTATE_SUFFIX_RE = re.compile(r"(?:^|\s)EST\.?$", re.I)


def is_estate_owner(first_name: str | None) -> bool:
    return bool(first_name and ESTATE_SUFFIX_RE.search(first_name))


def flag_estate_owners(conn) -> int:
    """Scan the owners table (both verticals) and add 'probate_inherited' wherever
    the estate-suffix pattern matches. Safe to re-run -- add_signal is INSERT OR
    IGNORE, so already-flagged parcels aren't duplicated."""
    rows = conn.execute(
        "SELECT parcel_id, first_name FROM owners WHERE first_name IS NOT NULL"
    ).fetchall()
    added = 0
    for row in rows:
        if is_estate_owner(row["first_name"]):
            add_signal(conn, row["parcel_id"], "probate_inherited",
                      detail=f"owner name indicates estate: {row['first_name']}",
                      source="owner_name_estate_pattern")
            added += 1
    conn.commit()
    return added


if __name__ == "__main__":
    from pipeline.db import connect
    conn = connect()
    n = flag_estate_owners(conn)
    conn.close()
    print(f"flagged {n} estate-owned parcels")
