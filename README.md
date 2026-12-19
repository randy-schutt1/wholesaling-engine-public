# Wholesaling Acquisition Engine — Palm Beach County, FL

A free, local lead-generation + qualification engine for real-estate wholesaling,
covering **two verticals**: single-family houses and **vacant land**. It scrapes
Palm Beach County public records, scores and underwrites leads (comps-based for
land, ARV-based for houses), regenerates an Excel tracker, and (for houses) pushes
qualified leads into **GoHighLevel** for outreach. GHL owns the CRM, cadences,
AI-voice qualification, and booking; this engine owns the intelligence.

> Read **[STRATEGY.md](STRATEGY.md)** first (houses) and the land-pivot plan for the
> land vertical's domain rationale — the operating plans everything inherits from.

## The model in one line
Find owners with a real problem + enough equity/spread + a reachable contact → be the
first, most human touch → convert the hand-raise into a contract you can assign.

## Division of labor
| Layer | Owner |
|---|---|
| Scrape → dedup → **score** → **underwrite (MAO)** → enrich → push | **This engine (Python)** |
| SMS/email cadence, AI-voice qualify, pipeline, booking | **GoHighLevel** |
| You | Close pre-qualified sellers + run disposition |

## Channels (see STRATEGY.md §7, §12)
- **Cold (primary): direct mail** to **A-tier only** — free mailing address, no consent
  regime, lowest legal risk. The scoring gate = the quality filter that controls spend.
- **Cold (supplementary):** email (CAN-SPAM) + manually-sent social DM where contact is found.
- **Warm (after they respond = consent):** SMS + AI-voice qualify. **No cold SMS** (FTSA risk).

## Layout
```
STRATEGY.md                 house-vertical operating plan (read first)
markets/land-market-shortlist.md   national land-market research (PBC = proven flagship)
data-sources/palm-beach-county.md  verified PBC free-data source map (both verticals)
config/scoring.yaml          house scoring weights + tiers
config/scoring_land.yaml     land scoring weights + tiers (tax_delinquent-led)
messaging/sequences.md       compliant SMS/email/DM copy — houses
messaging/land_sequences.md  compliant mail/email/DM copy — land
db/schema.sql                local SQLite store (properties/leads/owners/buyers), both verticals
pipeline/
  db.py                      connect() + idempotent migration + upserts
  scoring.py                 score_lead(), load_config_for_vertical()
  underwrite.py               mao(), underwrite() — reused by both verticals
  land_comps.py               comps-based ARV for land (price/acre, bulk-sale-aware)
  score_leads.py              vertical-aware scoring + underwriting pass
  export_excel.py             regenerates exports/wholesaling_tracker.xlsx
  digest.py                   builds the daily-digest email content (reads DB, no rescoring)
  ghl_client.py                sends the digest via GoHighLevel's v2 API
  run.py                      daily orchestrator — the "bird dog"
scrapers/
  arcgis_backbone.py          PBC house parcel backbone (live ArcGIS REST)
  land/arcgis_land_backbone.py  PBC land parcel backbone (inverted targeting)
  land/tax_delinquent_import.py manual CSV import for the delinquent-tax signal
.github/workflows/daily.yml  GitHub Actions nightly run (primary automation — see below)
launchd/                     local LaunchAgent plist (installed, then disabled — see below)
cron_daily.sh, start.sh      entry points (still used for on-demand/local runs)
tests/test_core.py           15 tests — scoring, underwriting, scraping, export
```

## Run
```bash
./start.sh                  # sets up venv on first run, runs the daily pipeline
# or directly:
./.venv/bin/python -m pipeline.run
./.venv/bin/python tests/test_core.py
```

## Daily automation — GitHub Actions (runs even when your Mac is off)

The nightly "bird dog" runs on **GitHub Actions**, not the local machine — this was
switched from a local `launchd` job specifically so it keeps running when your
computer is powered off. Workflow: `.github/workflows/daily.yml`.

- **Schedule:** 08:00 UTC daily (≈3-4am US Eastern depending on DST).
- **What it does:** checks out the repo → scrapes the PBC land backbone → scores +
  underwrites both verticals → regenerates `exports/wholesaling_tracker.xlsx` →
  **commits the updated DB + Excel export back to the repo** (GitHub Actions runners
  are ephemeral, so this is how state persists between nightly runs) → sends the
  daily digest email via GHL to `DIGEST_EMAIL_TO` (currently `you@example.com`,
  set directly in the workflow file).
- **Secrets required** (already set via `gh secret set`): `GHL_API_KEY`, `GHL_LOCATION_ID`.
- **Run manually:** `gh workflow run daily.yml` then `gh run watch` (or use the
  "Run workflow" button on the Actions tab at
  https://github.com/randy-schutt1/wholesaling-engine/actions).
- **Check recent runs:** `gh run list --workflow=daily.yml`
- **After a cloud run, sync your local checkout:** `git pull` (picks up the
  committed DB + Excel updates).
- **Change the schedule or recipient email:** edit `.github/workflows/daily.yml`
  directly (`cron:` and `DIGEST_EMAIL_TO:`), commit, push.

**Local `launchd` job — installed then disabled.** An earlier pass set up
`~/Library/LaunchAgents/com.wholesaling.land-daily.plist` for local nightly runs,
but that only executes while the Mac is on — the opposite of what was needed. It's
been `launchctl unload`ed (source still in `launchd/`, for reference/rollback) so it
doesn't duplicate GitHub Actions' nightly run and send a second email. Local runs
(`./start.sh` / `./cron_daily.sh` / `python -m pipeline.run`) still work fine for
on-demand testing — they'll also send the digest email if your local `.env` has
`GHL_API_KEY`/`GHL_LOCATION_ID`/`DIGEST_EMAIL_TO` set.

**Email delivery:** `pipeline/ghl_client.py` sends via GoHighLevel's v2 API
(upserts a GHL contact for the recipient, then sends an Email-type conversation
message) — no separate email provider needed since GHL was already part of the
architecture. `pipeline/digest.py` builds the content by reading what the
deterministic pipeline already scored — it never recomputes scoring itself.

## Status

**Land vertical (Palm Beach County) — built and live this pass:**
- ✅ Schema extended for land (acres, subdivision, tax-delinquent $, comps/MAO) — house data untouched (1,328 properties/657 leads intact)
- ✅ Land scoring config (`config/scoring_land.yaml`) — tax_delinquent is the highest-weighted signal, per domain research
- ✅ Land backbone scraper — same verified PBC ArcGIS service as the house scraper, inverted targeting. **4,491 real vacant-land parcels loaded county-wide**
- ✅ Comps-based underwriting (`pipeline/land_comps.py`) — handles real county-data quirks found during build: bulk-assemblage sales (one deed price replicated across many parcels), nominal $1/$10 family-transfer deeds, teardown/rebuild sale contamination
- ✅ Manual tax-delinquent CSV importer (PBC's published list is a PageSuite document, not a clean feed — confirmed via research)
- ✅ Excel export (`exports/wholesaling_tracker.xlsx`) — Land/House/Summary sheets, full deal-lifecycle columns, atomic regenerate
- ✅ 15/15 tests passing
- ✅ **Current real result: 300 A-tier, 1,001 B-tier land leads** in Palm Beach County
- ✅ Nightly `launchd` job installed and loaded (`com.wholesaling.land-daily`, 2:30am)
- 🔲 Morning digest trigger — blocked on scheduling-tool availability in this session, see "Daily automation" above
- 🔲 Zoning/road-access/utilities/flood-zone — nullable manual-research fields (not on the parcel service; needs a future spatial-layer join, see the land plan §0)
- 🔲 National market expansion beyond PBC — research-only shortlist exists (`markets/land-market-shortlist.md`); no other market has a scraper yet
- 🔲 Land outreach automation (mail-merge/GHL push) — messaging copy exists; sending pipeline not yet wired

**House vertical (from the prior build pass):**
- ✅ Strategy, data-source map, scoring config, message library, DB schema, deterministic core
- 🔲 Daily house-side scraping (lis-pendens/code/tax deltas), contact enrichment, GHL client, buyer-side detection — not yet built (Phase 2/3)

## Compliance (non-negotiable — see STRATEGY.md §7)
CAN-SPAM footer on every email · no cold SMS (FTSA) · human-sent DMs · suppression
checked before every send · attorney-reviewed assignment contract + consent language ·
secrets in `.env` only · audit log on imports/sends/opt-outs.
