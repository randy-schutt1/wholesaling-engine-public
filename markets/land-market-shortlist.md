# National Land Market Shortlist — Research Only

> **Documentation deliverable, no scraper work this round.** Palm Beach County is the
> proven flagship (see below); every other entry needs a live research/verification
> pass — matching the depth done for PBC in `data-sources/palm-beach-county.md` —
> before any scraper gets built against it. Do not assume any URL below is correct;
> they are candidate targets for that future research, not verified endpoints.

## Why this market type exists
Between the 1950s–70s, developers mass-platted huge rural subdivisions and sold tiny
lots sight-unseen to out-of-state buyers via mail and infomercials (Florida's General
Development Corporation being the most famous example — Port St. Lucie, Port
Charlotte, Port Malabar/Palm Bay). Decades later, a large share of those lots are
still owned by the original buyer's heirs or forgetful absentee owners quietly paying
small annual taxes — or not paying them at all. **Tax delinquency, not foreclosure or
code violations, is the dominant distress signal in this niche nationally.**

## Scoring rubric (illustrative weights — refine once real per-market data exists)

| Factor | Weight | What to check |
|---|---|---|
| Legacy platted-subdivision presence | 0–25 | Was the county subject to a 1950s–70s mass land-sale scheme (GDC, Deltona, similar)? |
| Tax-delinquency data accessibility | 0–20 | Is a delinquent/certificate list publicly downloadable, or gated like PBC's RealAuction? |
| Land-price affordability | 0–15 | Lower avg. price/lot = more small, quickly-assignable deals |
| Population/migration growth | 0–15 | Growing area = stronger eventual buyer demand for the lots |
| Data-source accessibility | 0–15 | Does the county run an ArcGIS/open-data parcel feed like PBC's (the single biggest build-cost driver)? |
| Competition density | 0–10 | Lower = less-picked-over lead pool (harder to verify remotely; treat as a soft factor) |

## Ranked candidates

### 1. Palm Beach County, FL — flagship, PROVEN this round
Live-verified via the county's ArcGIS `Parcels_and_Property_Details_WebMercator`
service: 12,488 `PROPERTY_USE='VACANT'` parcels county-wide; filtering to a sane
acreage/value band (0.05–2 acres, $1k–$80k) yields **1,891 real candidate parcels**,
concentrated in older inland subdivisions (Belle Glade, Riviera Beach, unincorporated
county); **404** stack owned-20-years-plus **and** out-of-state-owner simultaneously.
See `data-sources/palm-beach-county.md` and `scrapers/land/arcgis_land_backbone.py`.

### 2. Lee County, FL (Lehigh Acres / Cape Coral)
One of the largest GDC-era mass-platted-lot inventories in the country — the
textbook example the whole "land flipping" niche is built around. **Unverified:**
county GIS/open-data endpoint, tax-delinquent list accessibility.

### 3. Collier County, FL (Golden Gate Estates, Naples)
Enormous legacy acreage subdivision, well-established land-flip investor community
already active here (more competition, also more market liquidity/comps).
**Unverified:** GIS endpoint, data accessibility.

### 4. St. Lucie County, FL (Port St. Lucie)
Another GDC-era platted-lot market, very well known in the land-investing community.
**Unverified:** GIS endpoint, data accessibility.

### 5. Brevard County, FL (Palm Bay / Port Malabar)
Similar legacy-platted profile (General Development Corp). **Unverified:** GIS
endpoint, data accessibility.

### 6. Mohave County, AZ
Large legacy desert land-scheme inventory (recreational/RV-adjacent lots); a
frequently-cited market in the national land-investing community outside Florida.
**Unverified:** everything — needs a full research pass before consideration.

### 7. West Texas counties (not yet named)
Ranch/recreational land-flip culture is real here but the legacy-platted-subdivision
pattern is less pronounced than in FL/AZ — needs broader research just to identify
which specific counties fit the model before it can be ranked meaningfully.

## Next step
When ready to expand beyond Palm Beach County, run the same research process used for
PBC (a `general-purpose`/research agent pass verifying the county's parcel-data
portal, tax-delinquent list, and platted-subdivision history) against candidate #2 or
#3 first — both are Florida, so the compliance framework (FTSA, Ch. 475, mail-first
strategy) carries over unchanged; only the data-source specifics need re-verification.
