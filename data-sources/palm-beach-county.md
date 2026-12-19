# Palm Beach County — Free Public-Data Source Map

> Verified June 2026. Only `.gov` / official clerk & tax domains are authoritative —
> ignore look-alikes like `palmbeachcountypropertyappraiser.org/.us`.
> Items we could not confirm are marked **(unverified)**.

## Build-priority order
1. **PAPA bulk flat files** — backbone dataset, zero scraping.
2. **PBC ArcGIS parcel geometry / Parcels_and_Property_Details** — join on PCN, the
   actual live backbone the scrapers use (owner, sale, value, acreage, subdivision).
3. **Sunbiz bulk downloads** — de-anonymize LLC owners/buyers → principal addresses
   (the *bulk files*, not the interactive search — that's Cloudflare-blocked, §6).
4. ⛔ **~~Clerk Official Records (Landmark) — lis pendens + cash-buyer detection~~ —
   NOT AUTOMATABLE.** Verified 2026-07-01: live reCAPTCHA on the search form, even via
   headless browser. See §2A/§7.
5. ⛔ **~~eCaseView — foreclosure/eviction/probate status~~ — NOT AUTOMATABLE past
   guest login.** Verified 2026-07-01: reCAPTCHA required for search. See §2B.
6. **Owner-name pattern signals** (free, from data already in hand) — the estate/
   probate suffix detector (`pipeline/estate_signal.py`) is the actual working
   alternative to #5.
7. **Tax Collector / RealAuction + Clerk tax-deed** — tax-delinquent lists (per-season
   URL; the public list link is a PageSuite scanned document, not structured data —
   manual CSV import path exists, `scrapers/land/tax_delinquent_import.py`).
8. **Code enforcement (Accela / WPB Civic Access)** — distress signal; not yet built.

> ⚠️ **Data-refresh reality:** PAPA bulk files refresh only **~annually** (Aug/Nov).
> The *daily-changing* distress signals come from the **Clerk records, code
> enforcement, and tax sales** — not PAPA. So the daily cron pulls Clerk/code/tax
> deltas and joins them against the annually-refreshed PAPA backbone.

---

## 1. Property Appraiser (PAPA) — best free source ⭐
- Portal: `https://pbcpao.gov/` · parcel search `https://pbcpao.gov/search.htm`
- Sales search: `https://pbcpao.gov/AdvSearch/SalesSearch`
- **Bulk flat files (free):** `https://pbcpao.gov/departments/public_services.htm`
  (files hosted on `pbcclouddrive.pbcgov.org`)
- GIS/ownership: `https://pbcpao.gov/departments/gis.htm`

**Fields:** owner name, mailing addr, situs addr, PCN, year built, assessed/market/
taxable value, exemptions (incl. **homestead** = owner-occupied proxy), land + building
chars (beds/baths/sqft), full sale history (date, price, book/page, deed type, **sale
qualification code** = arms-length flag).

**Free bulk files to pull + join on PCN:** All Ownership (owner names), Situs
(addresses), DR-590 (tax roll), CAMA/PAS405E (characteristics), NAL-AA (701E), Vector
(parcel boundaries). CSV + fixed-format. Refresh ~annually.

**Access:** portal (no login) + **free bulk download** (the right path — reconstruct
nearly the full record set offline, no per-parcel scraping). No public REST API.
**Scrape:** unnecessary — use bulk. Web pages render fine, no captcha.
**ToS:** public-records data; standard FL §119.071 address exemptions remove some owners.

## 2. Clerk & Comptroller — Official Records + Courts
Site: `https://www.mypalmbeachclerk.com/`

### 2A. Official Records (Landmark Web) — `https://erec.mypalmbeachclerk.com/`
**Search by:** Name (grantor/grantee), **Document Type**, Case #, Book/Page,
**Consideration ($)**, **Parcel ID**, **Record Date Range**, Instrument #.
**Doc types:** deeds, mortgages, judgments, liens, **lis pendens**, plats, tax deeds. Images back to 1968.
**Foreclosure:** a FL mortgage foreclosure = recorded **Lis Pendens** → filter by doc
type + date here (better than case portal: filterable + party names + parcel).
**Access:** free portal, click-through User Agreement. No public bulk/API surfaced **(unverified)**.
**Probate/family docs recorded after 2002-06-04 are excluded from the web.**

**⛔ VERIFIED 2026-07-01 (via live Playwright session, not automatable):** traced the
full flow — disclaimer accept (`SetDisclaimer()`, an `<a onclick>` not a real button,
JS-only) lands on the real search page (`/search/index?...section=searchCriteriaName`),
which has genuine fields (party name, doc type, book type, date range, records-count
cap) confirming search **is** structurally there. But the search form has a **live
Google reCAPTCHA v2 widget baked directly into the page**
(`data-sitekey="6LdBHOorAAAAALwRLkAZpnNsfcp7qfFS4YIGIRTU"`, real iframe from
`google.com/recaptcha/api2`) — not a conditional abuse-fallback, present on page load
before any search is attempted. A `POST .../Search/ShowCaptcha` call fires as part of
normal page setup. **This means even a full headless browser (Playwright) cannot
automate a search here without solving a reCAPTCHA — a deliberate anti-automation
control, the same category as eCaseView's reCAPTCHA and Sunbiz's Cloudflare challenge
(see below).** Not attempted; this pipeline does not defeat CAPTCHA/bot-challenge
systems regardless of the tooling available. **Conclusion: liens, lis pendens, and
foreclosure data from Landmark Web are NOT automatable for this pipeline** — only a
human manually searching (which hits no challenge, since reCAPTCHA exists specifically
to distinguish humans from bots) can use this system. Treat as a manual/on-demand
research tool, not a pipeline data source.

### 2B. Court Case Search (eCaseView) — `https://appsgp.mypalmbeachclerk.com/ecaseview/`
**Covers:** civil (incl. **mortgage foreclosure**), county-court **eviction**, criminal, traffic.
**Access:** free guest search; optional free registration for more fields.
**⚠️ Rule 2.420 confidentiality:** **probate, family, guardianship, juvenile, Baker Act**
case *images* are restricted/excluded online → **probate is a weak online lead source
here** (you may see a case exists but not heirs/property; needs records request/in-person).
**Scrape:** server-rendered ASP.NET (login step alone is scriptable — a plain
`requests` session with the ASP.NET Core anti-forgery token pattern works).

**⛔ VERIFIED 2026-07-01:** guest login succeeds via a scriptable POST, but the
subsequent search step requires a **`RecaptchaToken`** hidden field — a Google
reCAPTCHA challenge, confirmed via a live traced login flow. Not automatable past the
login step; see `pipeline/estate_signal.py`'s docstring for the free alternative this
pipeline uses instead (an owner-name pattern already in scraped data, not a case-level
probate lookup).

## 3. Tax Collector — Delinquent / Certificates / Tax Deeds
- Tax Collector: `https://www.pbctax.gov/` · certificates `https://www.pbctax.gov/taxes/property-tax/tax-certificates-and-deeds/`
- **Tax-certificate (delinquent-lien) sale → RealAuction** (register to access; annual ~June 1, per Fla. Stat. 197.402). Delinquent list **is published** pre-sale via the vendor.
- **Tax DEED sales (Clerk) → `https://taxdeed.mypalmbeachclerk.com/`**
**Fields:** parcel/PCN, owner, address, tax amount/face value, certificate info; deed
auctions show opening bid, sale date, applicant.
**Scrape:** JS auction apps w/ registration gating; per-event batch files, not a clean feed.
**ToS:** bidder-facing; auto-access restricted. **Exact RealAuction PBC URL rotates per
season — verify on pbctax.gov each cycle (unverified to keystroke).**

**Verified 2026-06-30 (land pivot research):** the certificates page has a "View list"
button — the delinquent list **is publicly viewable without a RealAuction login**. But
it links to a **PageSuite** viewer, a digital-flipbook/scanned-document platform
typically used for a county's statutorily-required published legal notice (FL
delinquent lists are traditionally published as a newspaper legal notice). **Very
likely a scanned/paginated document, not structured CSV/API data** — exact column
layout unconfirmed. Practical conclusion: the manual CSV import path
(`scrapers/land/tax_delinquent_import.py`) is the right v1 design; full automation
would need a PageSuite-aware parser (or OCR), not a clean feed.

## 4. Code Enforcement
- **County (BOCC) Accela:** `https://aca-prod.accela.com/BOCC/Cap/CapHome.aspx?module=CodeEnforcement&TabName=Home`
- County PZB fine/lien search: `https://discover.pbc.gov/pzb/administration/Pages/Search-Services-Administration.aspx`
- **West Palm Beach:** Tyler **Civic Access** (via wpb.org dev-services, current URL **unverified**) + older eGovPlus `https://onestopshop.wpbgov.com/eGovPlus/code/codeenf.aspx`
- **Lake Worth Beach:** dedicated portal **not verified** → likely records request/manual.
**Fields:** case #, address, violation type, status, hearing/lien.
**Scrape:** Accela/Tyler = heavy ASP.NET/JS w/ viewstate; headless, session-heavy, usually no captcha.
**Note:** recorded code **liens** also appear in Clerk Official Records (§2A) — often the cleaner path.

## 5. GIS / Open Data (ArcGIS — most scrape-friendly)
- Open-data hub: `https://opendata2-pbcgov.opendata.arcgis.com/` (shp/CSV/GeoJSON; each layer
  has a FeatureServer queryable `?where=...&outFields=*&f=json`).
- County parcel MapServer (by PAPA): `https://maps.co.palm-beach.fl.us/arcgis/rest/services/Parcels/Parcels/MapServer`
  — live, Query supported, **1,000-record cap/query** (paginate `resultOffset`/`resultRecordCount`).
  ⚠️ **Layer 0 is geometry-only (FID/Id/Cached) — NO owner/value attributes.** Join to PAPA flat files via PCN.
- WPB city parcels (richer attrs, field list **unverified**): `https://wpbgisportal.wpb.org/server/rest/services/Parcel/Parcels_New/FeatureServer/0`
- ⭐ **Open Data "Parcels and Property Details (WebMercator)"** — joins parcels to property
  info, **100+ fields/parcel incl. owner names, sale date, sale price, taxes**; downloadable
  CSV/Excel/GeoJSON/Shapefile via the Hub. Likely a **richer + more current backbone than the
  annual PAPA flat files** for owner/sales data. Exact sale-field names (e.g. SALE_PRICE1/
  SALE_DATE1) **unverified** — confirm via the dataset's Data tab. **Financed/cash flag is NOT
  here** → still needs the Official Records mortgage join (§7).
- "Property Information Table" — owner + mailing address per parcel (confidential redacted).
**Socrata portal: none found (unverified).** PBC uses ArcGIS.

## 6. Sunbiz (FL corporate registry) — de-anonymize LLCs
- Search: `https://dos.fl.gov/sunbiz/search/` (`sunbiz.org`)
- **Bulk downloads: `https://dos.fl.gov/sunbiz/other-services/data-downloads/`** — Daily + Quarterly files, via browser or **SFTP/FTP**.
**Fields:** entity name, status, doc #, filing dates, **principal address, mailing address,
registered agent + address, managers/members (Authorized Persons)**, annual-report history, images.
**LLC workflow:** owning/buying LLC → registered agent + manager names/addresses → the human behind the entity.
**Access:** free search + free bulk (10 corp files by last digit 0–9; large fixed-format).
**Scrape:** bulk removes need to scrape; join LLC names to owner/buyer lists locally. No paywall.

**⛔ VERIFIED 2026-07-01:** the **search application** (`search.sunbiz.org`) is behind
an **active Cloudflare bot-challenge** — a live `curl -I` probe returned
`cf-mitigated: challenge` with a Cloudflare Turnstile CSP reference. Not automatable,
same policy as Landmark Web/eCaseView below — a deliberate control, not JS complexity.
**The bulk downloads above are unaffected** (plain FTP/SFTP/HTTP file downloads, no
challenge) — that remains the correct way to look up LLC principals at scale. Only the
interactive one-name-at-a-time search UI is blocked; a human can still use it directly
in a browser (see `pipeline/contact_links.py`'s `entity_links()`, which points there).

---

## 7. Buyer-side detection (disposition — same sources)

**⛔ Cash-purchase detection via Landmark deed-vs-mortgage matching is NOT
automatable** — see §2A's verified finding: Landmark Web's search form has a live
reCAPTCHA baked in, blocking automated search regardless of tooling (plain HTTP or
headless browser). The design below is preserved for reference (a human could still
do this manually, low-volume) but is not implemented in the pipeline.

**Cash purchase** = deed (WD/SWD) in Official Records with **no concurrent purchase-money
mortgage** for same buyer/property/closing date. Pull `Doc Type=Deed` + `Doc Type=Mortgage`
over a date range from Landmark (§2A); a deed w/ no matching mortgage ≈ cash. All needed
fields (parties, date, consideration) are in that one system.

**Repeat investor / LLC buyer ranking:** Landmark Name Search is **one-name-at-a-time**
(no free "group by grantee"). To rank buyers by volume county-wide, use **PAPA bulk
(Ownership + sales/CAMA)** → aggregate by owner name → entities owning multiple parcels →
cross-ref **Sunbiz** for principals' contact addresses.

**Repeat-LLC the clean way:** Landmark **grantee-name search** lists every property an LLC
bought (name-indexed, not one-doc-at-a-time) = that buyer's buy box. Confirm multi-parcel
holdings via PAPA owner search / the **All-Ownership flat file** (group by owner → parcel count).

**PAPA SalesSearch:** filterable by date range (90d/6mo/1yr presets), price min–max, sqft,
use type, location, and a **Sales Type filter** incl. *"Qualified sale"*. Columns: PCN, owner
name, book/page (→ links to the deed), year. **Qualification codes (FL DOR):** `01` = arms-
length qualified by deed, `02` = arms-length qualified by evidence; other codes = non-arms-
length (family, foreclosure, deed-in-lieu, corporate/affiliate). **Target qualified arms-length
(01/02)** to drop junk comps. Table: `https://floridarevenue.com/property/Documents/salequalcodes_aft01012026.pdf`.
Direct cash/financed flag **not in any layer** — infer cash via deed-vs-mortgage join (§ above).

---

## 8. Contact data (phone/email) — the hard problem + bottom line
Public records give **names + mailing addresses** (and LLC principal addresses via Sunbiz)
— **NOT phone or email.** Those exist only on third-party people-search sites:

| Site | Free fields | Anti-bot | ToS / legal |
|---|---|---|---|
| TruePeopleSearch | phones, maybe email, addresses, relatives, age | **Cloudflare, blocks non-browser, US-only, no API** (confirmed) | FCRA-disclaimed; ToS bar automated/commercial use |
| FastPeopleSearch | phones, addresses, relatives | anti-bot / rate-limit | same posture (verbatim ToS **unverified**) |
| ThatsThem | phone, email, address; reverse lookup | lighter, still anti-automation | FCRA-disclaimed (verbatim ToS **unverified**) |

**Bottom line (this is the crux of the whole free-data plan):**
1. Scraping these is **against ToS and technically defended** (Cloudflare) → brittle, ban-prone, not a reliable feed.
2. **Data quality is poor** → stale/wrong-person numbers waste spend and misfire.
3. **TCPA:** cold marketing SMS to a cell needs prior express **written** consent; scraped numbers have none → **$500–$1,500 per text**.
4. **Florida FTSA (mini-TCPA):** stricter, private right of action **$500/violation**, heavy FL class-action activity → **the single biggest legal risk in this plan** (you're texting FL owners).
5. **DNC:** scrub federal Do-Not-Call.

**Recommended posture for free-records-only:** treat **direct mail to the owner mailing
address** (free from PAPA Ownership file / Sunbiz principal address) as the **primary cold
channel** — no phone/email, no consent regime, lowest legal risk. Reserve SMS/email/AI-voice
for **leads who respond first** (they self-supply contact + consent in one step). Free
people-search should at most be **manual one-off lookups**, never an automated feed.
