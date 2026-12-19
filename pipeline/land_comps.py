"""Comps-based 'ARV' for land — price-per-acre from recent nearby land sales,
computed entirely from data already in the DB (no new external API).

Land underwriting doesn't use ARV*0.70-repairs like house flips (no rehab risk); it
uses recent comparable land-sale price/acre for the same subdivision (falling back to
zip if too few samples) times the subject parcel's acreage.
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass


@dataclass
class CompResult:
    price_per_acre: float
    sample_size: int
    basis: str  # 'subdivision' | 'zip'


MIN_ARMS_LENGTH_PRICE = 2_000    # screens out $1/$10 quitclaim/family-transfer deeds
MAX_COMP_SALE_PRICE = 150_000    # matches scrapers/land/arcgis_land_backbone.py's
                                  # MAX_MARKET_VALUE targeting band. A comp sale priced
                                  # above this is almost never a raw-legacy-lot sale --
                                  # it's typically a teardown/spec-rebuild transaction
                                  # (parcel was improved at time of sale, demolished
                                  # since -- currently vacant but not comparable to what
                                  # we're actually trying to buy) or an assemblage
                                  # artifact that slipped past the bulk-sale filter.


def _trim_outliers(values: list[float]) -> list[float]:
    """Drop values outside 1.5*IQR. With small comp samples a single bad value
    (e.g. a bulk-assemblage sale) can otherwise dominate the median."""
    if len(values) < 4:
        return values
    s = sorted(values)
    n = len(s)
    q1 = s[n // 4]
    q3 = s[(3 * n) // 4]
    iqr = q3 - q1
    if iqr <= 0:
        return values
    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    trimmed = [v for v in values if lo <= v <= hi]
    return trimmed or values  # never return empty


def price_per_acre_comps(conn, subdivision_name: str | None, zip_code: str | None,
                          months_back: int = 60, min_samples: int = 4) -> CompResult | None:
    """Median last_sale_price/acres among recent land sales, subdivision-matched
    first, falling back to zip if too few samples.

    Two known PBC data-quality issues handled explicitly:
    - Nominal ($1/$10) quitclaim/family-transfer deeds are not arms-length sales ->
      floored out via MIN_ARMS_LENGTH_PRICE.
    - Multi-parcel bulk/assemblage sales record the SAME total transaction price on
      EVERY parcel in the conveyance (confirmed: one $4.3M sale recorded identically
      on 7 different parcels with 7 different acreages on the same date). There is no
      per-lot price to recover from these, so any (price, date) pair shared by 2+
      parcels is treated as a bulk sale and EXCLUDED entirely from the comp pool
      (not deduped to one row — a single instance would still carry a nonsensical
      $/acre, since the acreage denominator only covers one of the parcels the price
      actually paid for).
    An IQR outlier trim on the surviving $/acre values is a second line of defense
    against remaining noise."""
    def _query(where_col, where_val):
        rows = conn.execute(
            f"SELECT last_sale_price, last_sale_date, acres FROM properties "
            f"WHERE vertical='land' AND {where_col}=? "
            f"AND last_sale_price BETWEEN ? AND ? "
            f"AND acres > 0 AND last_sale_date IS NOT NULL "
            f"AND julianday('now') - julianday(last_sale_date) <= ?",
            (where_val, MIN_ARMS_LENGTH_PRICE, MAX_COMP_SALE_PRICE, months_back * 30.44),
        ).fetchall()
        counts: dict[tuple, int] = {}
        for r in rows:
            key = (r["last_sale_price"], r["last_sale_date"])
            counts[key] = counts.get(key, 0) + 1
        return [r["last_sale_price"] / r["acres"] for r in rows
                if r["acres"] and counts[(r["last_sale_price"], r["last_sale_date"])] == 1]

    if subdivision_name:
        ppas = _trim_outliers(_query("subdivision_name", subdivision_name))
        if len(ppas) >= min_samples:
            return CompResult(round(statistics.median(ppas), 2), len(ppas), "subdivision")

    if zip_code:
        ppas = _trim_outliers(_query("zip", zip_code))
        if len(ppas) >= min_samples:
            return CompResult(round(statistics.median(ppas), 2), len(ppas), "zip")

    return None


def comp_arv_for_parcel(conn, parcel_id: str, months_back: int = 60,
                        min_samples: int = 4) -> dict | None:
    """Look up the parcel's acres/subdivision/zip, return {arv, price_per_acre,
    sample_size, basis} or None if no comps found."""
    row = conn.execute(
        "SELECT acres, subdivision_name, zip FROM properties WHERE parcel_id=?", (parcel_id,)
    ).fetchone()
    if not row or not row["acres"]:
        return None
    comp = price_per_acre_comps(conn, row["subdivision_name"], row["zip"],
                                months_back=months_back, min_samples=min_samples)
    if not comp:
        return None
    return {
        "arv": round(row["acres"] * comp.price_per_acre, 2),
        "price_per_acre": comp.price_per_acre,
        "sample_size": comp.sample_size,
        "basis": comp.basis,
    }
