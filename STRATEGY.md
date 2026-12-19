# Wholesaling Acquisition System — Operating Strategy

> Written from the seat of an investor who made the first $100K in assignment fees
> before touching flips, rentals, or notes. This is the plan we build the agents
> around. Everything downstream (scoring config, sequences, the daily-leads agent)
> inherits from this document.

---

## 0. The one-sentence business

> Find owners with **a real problem + enough equity/spread + a reachable contact**,
> be the **first and most human** voice that reaches them, and convert the
> hand-raise into a signed purchase contract I can assign.

Everything else — the AI, the data, the emails — is plumbing for that sentence.

---

## 1. Where ChatGPT is right (keep these)

- **Lead *stacking* beats single-signal lists.** Absentee + vacant + code violation
  + owned 15 yrs is a deal; any one of those alone is noise. ✅
- **Score every lead, work tiers, not the whole list.** ✅
- **MVP before automation.** Don't let me build a cathedral before I've talked to
  20 sellers. ✅
- **Compliance is non-negotiable** — CAN-SPAM, TCPA, FL Ch. 475, suppression list,
  attorney-reviewed assignment contract. ✅
- **Motivation-specific messaging** (probate ≠ tired landlord ≠ code violation). ✅
- **A thin credibility/booking page, not a full website.** ✅

## 2. Where ChatGPT is wrong (this is the expensive part)

### ❌ Mistake #1 — Email as the *engine*. It's the weakest channel in wholesaling.
The honest channel ROI ladder for off-market sellers:

| Rank | Channel | Why |
|---|---|---|
| 1 | **Cold call + SMS** to skip-traced lists | Highest contact + reply rate; speed-to-conversation |
| 2 | **Direct mail** (postcards / yellow letters) | Works on the exact demographic — older, distressed, mail-responsive owners |
| 3 | **PPC / SEO inbound** ("sell my house fast [city]") | Pre-motivated, but costs per lead |
| 4 | **Cold email** | **Last.** And here's why ↓ |

Cold email is last because:
- You rarely have a **verified personal email** tied to an off-market distressed owner. Skip-trace email hit-rates are low and dirty.
- **B2C deliverability to Gmail/Yahoo is brutal**, especially a fresh domain blasting "we buy houses." You'll land in spam and never know.
- The motivated-seller demographic (probate, elderly, tax-delinquent) **skews to phone and mail**, not inbox.

**Decision:** Email is a *supporting touch* inside a multi-channel cadence, never the spine. If I insist on email-first, I'm training the weakest muscle.

### ❌ Mistake #2 — "Get a list updated daily" hand-waves the only thing that costs money: DATA.
The AI cannot conjure accurate owner contact data. A daily-fresh distressed list with skip-traced phones/emails comes from **paid sources**:

| Need | Tools |
|---|---|
| Lists + stacked filters + comps | **PropStream** (~$99/mo), ListSource, BatchLeads, DealMachine |
| Skip tracing (phone/email per record) | BatchSkipTracing, IDI, ~$0.07–0.25/record |
| County records (tax-delinquent, code, probate, lis pendens) | Palm Beach County Clerk + Property Appraiser (free, scrape-able) |
| Email validation | NeverBounce / ZeroBounce |

**The agent's job is to orchestrate and prioritize data I pay to acquire — not to source it from thin air.** Budget for data is the real gate, not Claude tokens.

### ❌ Mistake #3 — No underwriting. "Qualified" isn't just motivated — it's *motivated + spread*.
A wholesaler lives on one formula:

```
MAO (Max Allowable Offer) = (ARV × 0.70) − Estimated Repairs − My Assignment Fee
```

A motivated seller with no equity / no spread is **not a lead** — it's a dead end. ChatGPT's scoring measures pain but never measures *money*. We add a **deal-math module** so every A-tier lead ships with a comp-based MAO range. That's what makes it *qualified*.

### ❌ Mistake #4 — Sequence length is glorified; speed-to-lead is ignored.
The deal goes to whoever calls back in **5 minutes** when a seller raises a hand — not to email #7. The single most valuable automation we build is: **detect a hand-raise → alert me instantly → hand me a ready acquisition script + the deal math.** That beats any 8-touch drip.

---

## 3. What the AI agent should *actually* do (its real job)

AI is good at exactly the parts of this business that are repetitive judgment:

1. **Stack & score** the daily list (deterministic rules — see scoring config).
2. **Orchestrate enrichment** (call skip-trace / validation APIs, attach sources).
3. **Run the deal math** — pull comps, estimate ARV, compute MAO range.
4. **Draft motivation-specific touches** across channels (mail copy, SMS, email, call opener) — for *my approval*, not auto-blast.
5. **Detect & classify replies**, summarize seller motivation, flag hand-raises **fast**.
6. **Prep me for the call** — one-screen brief: who, property, distress signals, equity, MAO, suggested opener, objections.
7. **Keep the pipeline honest** — suppression, follow-up timing, dead-lead recycling.

**The daily deliverable I actually want:** a short, ranked shortlist of A-tier owners, each with a reason, verified contact, comp-based MAO, and a one-line opener. That shortlist *is* the product. Not "emails sent."

---

## 4. Cadence (multi-channel, not 12 emails)

Per the lead, staggered across channels — never all email:

| Touch | Day | Channel |
|---|---|---|
| 1 | 1 | Call attempt + voicemail (A-tier) / Postcard (B-tier) |
| 2 | 2–3 | SMS (consent-aware) or email |
| 3 | 7 | Call attempt |
| 4 | 14 | Postcard / letter |
| 5 | 30 | Email + SMS |
| 6 | 60 | Call + voicemail |
| 7 | 90 | Postcard |
| 8 | 180 | Soft check-in (email/SMS) |
| — | 365 | Annual reactivation |

6–8 *thoughtful, multi-channel* touches over 6–9 months, recycle yearly if not opted out.

---

## 5. Lead scoring (refined — equity & spread weighted)

Distress signals get you *attention*; equity/spread gets you a *deal*. Reweighted:

```
# Motivation signals
absentee_owner            +15
vacant                    +20
code_violation            +15
tax_delinquent            +15
probate / inherited       +15
pre_foreclosure / lis_pendens +20
tired_landlord (eviction filed) +15
out_of_state_owner        +10
owned_10y_plus            +10
expired_listing           +10

# MONEY signals (ChatGPT under-weighted these)
high_equity (>50%)        +25   # raised — this is the deal
spread_meets_70pct_rule   +25   # comp-based MAO leaves room + fee

# Disqualifiers
low/no_equity             -40
recently_sold/refinanced  -20
newer_luxury (no spread)  -15
corporate/institutional   -10   # unless intentionally targeted
on_suppression_list       = HARD EXCLUDE
```

Tiers: **A 75–100** (call + full multi-channel) · **B 50–74** (mail + light cadence) · **C 30–49** (annual recheck) · **D <30** (ignore).

---

## 6. Build roadmap (restrained MVP first — agree with ChatGPT here)

- **Phase 0 — Foundation (now):** this strategy, scoring config, motivation-based
  message library (all channels), deal-math sheet, compliance one-pager, suppression
  list. *No sending yet.*
- **Phase 1 — Manual MVP:** scrape 100–300 stacked leads from PBC county records →
  manual review → manually find contact on the top A-tier → load into GHL → approve
  the AI-drafted SMS/email → learn what sellers actually respond to. (CRM, cadence,
  booking = GHL, not hand-built.)
- **Phase 2 — Semi-automated engine:** Python pipeline = scrapers + dedup + scoring +
  deal-math + contact-enrichment + **GHL API push** (create contact/opportunity, set
  custom fields + tags, trigger workflow). GHL runs the cadence + AI-voice qualify +
  booking. We own the **daily A-tier shortlist**; GHL owns outreach.
- **Phase 3 — Scheduled agents:** daily cron → scrape → dedup → score → underwrite →
  enrich → push qualified A/B leads to GHL with the right tag → GHL fires the
  SMS/email cadence → hand-raisers routed to AI voice qualify → booked on my
  calendar. Human approval gate on outbound stays until I trust the funnel.

**Hard rule: human approval before any outbound send, through Phase 2.**

---

## 7. Compliance guardrails (build them in, don't bolt them on)

- **CAN-SPAM:** truthful headers, no deceptive subject lines, physical postal
  address in every email, working one-click opt-out.
- **TCPA + Florida FTSA (texts/calls/AI voice):** the real risk, and Florida is a
  class-action hotspot. The **FTSA (Florida Telephone Solicitation Act)** governs
  automated calls/texts to FL numbers and is heavily litigated. **AI voice = an
  artificial/prerecorded voice = the strictest tier** — prior express *written*
  consent generally required for automated/artificial-voice telemarketing to
  cell/residential lines. So: **AI voice only on engaged/consented leads, never cold
  scraped numbers** (see §10). No autodialed marketing texts without consent. Scrub
  DNC. Attorney-approved consent + opt-out language before any campaign.
- **FL Ch. 475:** act as **principal** to my own purchase contract and **assign my
  contractual interest** — do not market someone else's property like a broker.
  Florida real estate attorney reviews the assignment contract + marketing language
  before any campaign.
- **Direct mail:** the lowest-burden channel — **no FTSA, no TCPA, no CAN-SPAM, no
  consent** required. Just keep copy honest (no fake "official notice"/urgency), honor
  opt-out requests, and suppress on request. This is *why* it's the primary cold channel.
- **Suppression:** any "stop / remove me / unsubscribe / no thanks / don't contact"
  → `do_not_contact = true`, timestamped, permanent, checked before every touch
  (mail, email, DM, and SMS alike).
- **Data ethics:** only approved/licensed data sources; API keys in `.env`; audit
  log every import, score change, send, and opt-out.

---

## 8. The credibility layer (thin, not a website)

One page: "We buy houses as-is" · about/company · service area · simple form ·
booking link (Calendly) · phone · privacy policy · physical mailing address ·
clear unsubscribe handling. Separate outreach domain from any real brand domain.

---

## 9. Decisions (locked 2026-06-29)

- **Budget: $0 / free public records only.** No PropStream, no paid skip tracing.
  The agent scrapes Palm Beach County public portals daily. *Slow is acceptable.*
- **Channels: Direct mail (PRIMARY cold) + email + manually-sent social DM → SMS +
  AI voice (warm).** Mail is **gated to QUALITY leads only** (A-tier: 2+ stacked
  motivation signals + a money signal + positive MAO). Mail needs no phone/email and no
  consent regime → lowest legal risk + cost throttled by quality. Responders self-supply
  contact + consent → then SMS + AI-voice qualify. See §7, §10, §12.
- **Outreach/CRM stack: GoHighLevel.** GHL owns CRM, SMS/email cadences, suppression,
  booking calendar, pipeline stages, reply capture, and the AI voice agent. Our
  Python engine feeds GHL qualified leads via API. See §10.
- **Starting from zero** — no existing list. Build the importer around scraped county data.
- **Market: Palm Beach County, FL** — WPB, Lake Worth, Boynton Beach, Riviera Beach,
  Greenacres, Lantana, Palm Springs.
- **Operating model: automation generates + qualifies; I (human) only call
  *pre-qualified* leads to close.** My phone time is reserved for sellers already
  filtered for motivation + equity + spread.
- **Buyers list is a first-class deliverable, built in parallel** — same county
  scrapers, opposite side of the transaction (see §11). A deal with no buyer is dead
  weight; disposition is half the business.

### Contact-data bottleneck — SOLVED by mail-first (updated 2026-06-29)
Free county records give **property + owner name + mailing address** — but **not phone
or email**. **Direct mail uses the free mailing address, so the cold channel needs no
phone/email at all** — the bottleneck only ever mattered for cold SMS/email, and mail
routes around it. The owner self-supplies phone/email/consent *when they respond.*

- **Cold (primary): direct mail** to quality-gated A-tier owners. No consent regime.
- **Cold (supplementary): email + manually-sent social DM** where contact is easily found.
- **Warm (after they reply): SMS + AI-voice qualify** (now consented → FTSA-safe).

**Quality gate before any stamp is spent:** only A-tier leads mail (config: `mail`
in `scoring.yaml` tier actions). A-tier requires 2+ motivation signals **and** a money
signal **and** positive MAO — so mail spend tracks lead quality, never volume.

**AI contact enrichment is now SECONDARY** (warm-support / optional supplementary email
+ DM), not the cold backbone — see §12. Still: never cold-SMS scraped FL numbers (FTSA),
human-send DMs, suppression-check before every touch.

### Still open
- **Entity** — LLC + business bank + EIN in place for contracts/assignments?
- **GHL sub-account + a dedicated SMS/voice number provisioned** (A2P 10DLC
  registration done for SMS deliverability)?
- **Outreach domain** (separate from any real brand) connected to GHL for email.

---

## 10. Architecture — our engine vs. GoHighLevel

**Division of labor (don't rebuild what GHL already does):**

| Layer | Owner | Responsibility |
|---|---|---|
| Lead **generation** | **Our Python engine** | Scrape PBC county records, dedup, score, underwrite (MAO), enrich contact |
| Lead **handoff** | **Our engine → GHL API** | Push qualified contact + opportunity, set custom fields + tags, trigger workflow |
| Lead **outreach** | **GHL** | SMS + email cadences, suppression, reply capture |
| Lead **qualification** | **GHL AI Voice** | Calls *engaged* leads, qualifies motivation/condition/timeline/price |
| Lead **booking + pipeline** | **GHL** | Calendar, pipeline stages, hand-raise routing to me |

**The flow:**
```
[cron, daily]
 PBC scrapers → dedup → score (scoring.yaml) → underwrite (MAO) → enrich contact
      → POST to GHL: upsert Contact + Opportunity
        · custom fields: property_addr, motivation_signals, lead_score, tier,
          arv_est, repair_est, mao_low, mao_high, equity_est, source_links
        · tags: tier:A, motiv:probate, market:lake-worth …
        · add to GHL workflow by tier/motivation
 GHL workflow → motivation-specific SMS/email (from messaging/sequences.md)
      → reply / booking = HAND-RAISE
        → route to GHL AI Voice agent → qualify → book on my calendar
        → I run the acquisition conversation & write the contract
```

**Why this split is right:**
- GHL is the system of record + sender; our engine is the system of *intelligence*.
- Scoring/underwriting stay in version-controlled Python (deterministic, free, testable)
  — not buried in GHL workflow UI.
- If we ever leave GHL, the valuable asset (the engine + data) is portable.

**Integration build target (Phase 2):** a thin `ghl_client` module wrapping the GHL
v2 API — upsert contact, create/update opportunity, set custom fields, add tags,
add-to-workflow. Secrets (`GHL_API_KEY`, `GHL_LOCATION_ID`) in `.env`. Idempotent
upserts keyed on parcel_id + owner so daily re-runs don't duplicate.

**AI voice — engaged-only rule (compliance, see §7):** the GHL AI voice agent is
triggered by a hand-raise event (SMS/email reply or booking), **never** by a fresh
scraped row. Cold AI-dialing scraped numbers = FTSA/TCPA class-action exposure.

---

## 11. Buyers / Disposition engine (build in parallel with sellers)

> A signed contract with no buyer is a liability, not an asset. The money is realized
> on the **assignment** — so the buyers list is built alongside the sellers list, from
> the **same county data, queried from the buyer side.**

### Finding cash buyers for free (same scrapers, opposite side)
The public record *is* the buyers list. Detection rules:

```
cash_purchase        = deed recorded WITH NO concurrent purchase-money mortgage
active_investor      = same grantee (esp. an LLC) on 2+ arms-length deeds / 12 mo
landlord_buyer       = absentee owner + recently acquired + (rental/non-homestead)
flipper_buyer        = bought distressed + resold within ~12 mo at a markup
```

| Free source | What it yields for buyers |
|---|---|
| PBC Clerk Official Records (deeds) | Grantee (buyer) name, date, doc type; mortgage presence = cash detection |
| PBC Property Appraiser sales history | Sale price/date, buyer entity, repeat-purchase patterns |
| **Sunbiz** | Unmask LLC buyer → managers / registered agent → mailing address |
| Recorded mortgages (private lenders) | Who funds local investors (their borrowers = cash-ish buyers) |

### Buyer profile we store (per investor)
`entity_name, principals, contact, # purchases (12mo/24mo), avg price, price range,
zips/cities bought, property types, est. strategy (buy-hold vs flip), last purchase`
→ this is the buyer's inferred **buy box.**

### Disposition matching (the payoff)
When a property goes under contract, the engine ranks buyers by fit:
```
match_score = zip/city overlap + price-band fit + property-type fit
            + recency/frequency of buying + strategy fit (flip vs hold)
```
→ outputs the top N buyers to blast the deal to first. Buyers also live in GHL
(separate pipeline/tag: `type:buyer`) so disposition blasts reuse the same SMS/email
infra — buyers opted-in to deal alerts, which also cleans up the consent picture.

### Buyer outreach
Buyers are a *warm* audience by nature (they want deals). The first SMS/email isn't a
pitch — it's "I wholesale off-market deals in {{areas}}, want on the buyers list?"
Once they opt in, every future deal blast is consented (no FTSA problem). Building this
list early means day-one disposition speed when the first contract lands.

---

## 12. Cold outreach + contact enrichment

> All cold outreach runs on the **quality-gated A-tier shortlist** only. **Direct mail
> is the primary cold channel** (free address, no consent). Enrichment is *secondary* —
> it only adds email/DM touches where contact is easily and confidently found.

### Direct mail (primary cold channel)
- Pull `owner.mailing_address` (free from PAPA Ownership / Open-Data). No phone/email needed.
- **Only A-tier mails** (`mail` action in `scoring.yaml`). Quality gate = spend control.
- Engine emits a **mail-merge CSV** (or PDFs via a print-mail API like Lob/PostGrid) →
  motivation-specific postcard/letter from `messaging/sequences.md`.
- Every piece carries a response path: call/text number + a short URL/QR to a simple
  booking/form. The response *is* the consent + contact handoff.
- Suppress-check before printing; honest copy (no fake "notice"); log to `audit_log`.

### Enrichment agent — input → output
**Input (from the engine):** owner first/last (or LLC), mailing address, property address, city.
**Looks up (browser-driven, one at a time, polite delays):**
- Phone + email via people-search (ThatsThem is lightest; TruePeopleSearch is Cloudflare-walled).
- Social profiles via web search: `"{name}" {city} facebook/instagram/linkedin`.
- LLC owners → Sunbiz principal → then people-search the human.
**Output per lead:** candidate `phone`, `email`, `social_urls[]`, each with a
`confidence` (high/med/low) + `source`. Stored in `contacts` (schema already has
`confidence`, `verified`). **Nothing is auto-sent.**

### Human approval gate (non-negotiable)
A daily review queue shows each A-tier lead + its matched contacts + confidence. You
approve/reject. Only approved, verified contacts flow to outreach. This is the defense
against wrong-person TCPA/DM mistakes.

### Cold outreach order (by legal risk — see §7)
1. **Direct mail** (no FTSA/TCPA/CAN-SPAM): primary. Free address, honest copy, suppress-check.
2. **Email** (CAN-SPAM): where an email is found. Physical address + opt-out in footer.
3. **Social DM** (platform ToS): AI **drafts**, **human sends** manually. Never automate
   DMing (instant bans). Wrong-person check before sending.
4. **SMS: WARM ONLY.** Never cold-text a scraped FL number (FTSA $500/text). SMS opens
   only after the lead responds → then GHL SMS + AI-voice qualify.

### Flow
```
Quality-gated A-tier shortlist
   → DIRECT MAIL (mail-merge CSV / print API)        [primary, no contact lookup needed]
   → (optional) enrichment agent → confident email/DM → HUMAN APPROVAL → send
      → owner responds (call/text/QR/form) = consent + contact
         → GHL: SMS + AI-voice qualify → book → I close
```

### Guardrails (build into the enrichment module)
- Per-site rate limit + randomized delay; respect robots where applicable; small daily cap.
- Confidence scoring (name + city + age/relatives corroboration); default low unless corroborated.
- Suppression check before every send (phone/email/social handle).
- Audit-log every lookup + send (`audit_log` table).
- If people-search access degrades/blocks, **degrade gracefully** — queue the lead for
  manual lookup, don't hammer.
