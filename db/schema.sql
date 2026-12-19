-- Wholesaling engine — local SQLite store. Free, portable, version-controlled schema.
-- One DB holds both SELLER leads and BUYER records (same county data, two sides).

PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

-- ============================ PROPERTIES ============================
CREATE TABLE IF NOT EXISTS properties (
    parcel_id        TEXT PRIMARY KEY,         -- PBC Property Control Number (PCN)
    address          TEXT,
    city             TEXT,
    state            TEXT DEFAULT 'FL',
    zip              TEXT,
    property_type    TEXT,
    beds             INTEGER,
    baths            REAL,
    sqft             INTEGER,
    year_built       INTEGER,
    assessed_value   REAL,
    market_value     REAL,
    last_sale_date   TEXT,
    last_sale_price  REAL,
    homestead        INTEGER,                  -- 1 = homestead exemption (proxy: owner-occupied)
    latitude         REAL,
    longitude        REAL,
    source           TEXT,
    source_updated_at TEXT,
    -- land vertical (nullable; house rows leave these NULL)
    vertical         TEXT DEFAULT 'house',      -- 'house' | 'land'
    acres            REAL,
    zoning           TEXT,                      -- manual-research field (see data-sources doc)
    road_access      TEXT,                      -- 'paved'|'unpaved'|'easement'|'landlocked'|'unknown'
    utilities        TEXT,                      -- e.g. "water,electric" or "none"
    flood_zone       TEXT,
    buildable        INTEGER,                   -- 1/0/NULL(unknown)
    subdivision_name TEXT,
    plat_book_page   TEXT,
    tax_delinquent_amount REAL,
    hoa_delinquent   INTEGER,
    hoa_poa_name     TEXT,
    created_at       TEXT DEFAULT (datetime('now')),
    updated_at       TEXT DEFAULT (datetime('now'))
);

-- ============================ OWNERS ============================
CREATE TABLE IF NOT EXISTS owners (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    parcel_id        TEXT REFERENCES properties(parcel_id) ON DELETE CASCADE,
    first_name       TEXT,
    last_name        TEXT,
    entity_name      TEXT,                     -- set if LLC/corp owner
    mailing_address  TEXT,
    mailing_city     TEXT,
    mailing_state    TEXT,
    mailing_zip      TEXT,
    owner_occupied   INTEGER,
    absentee_owner   INTEGER,                  -- mailing addr != property addr
    out_of_state     INTEGER,                  -- mailing state != FL
    source           TEXT,
    UNIQUE(parcel_id)
    -- NOTE: was UNIQUE(parcel_id, first_name, last_name, entity_name) -- broken,
    -- because SQL NULL != NULL means that never deduped individual owners (whose
    -- entity_name is always NULL). One owner row per parcel is what the rest of the
    -- codebase actually assumes (LEFT JOIN owners ON parcel_id everywhere). See
    -- pipeline/db.py's _migrate() for the one-time cleanup of pre-existing duplicates.
);

-- ============================ DISTRESS SIGNALS ============================
-- One row per detected signal; lets a property "stack" multiple signals.
CREATE TABLE IF NOT EXISTS distress_signals (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    parcel_id    TEXT REFERENCES properties(parcel_id) ON DELETE CASCADE,
    signal_type  TEXT NOT NULL,                -- matches keys in config/scoring.yaml
    detail       TEXT,                         -- e.g. case number, violation code
    source       TEXT,                         -- which portal it came from
    source_url   TEXT,
    detected_at  TEXT DEFAULT (datetime('now')),
    UNIQUE(parcel_id, signal_type, detail)
);

-- ============================ LEADS (seller side) ============================
CREATE TABLE IF NOT EXISTS leads (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    parcel_id          TEXT UNIQUE REFERENCES properties(parcel_id) ON DELETE CASCADE,
    lead_score         INTEGER,
    lead_intensity     REAL,                   -- ranking score WITHIN a tier (score plateaus at 100)
    tier               TEXT,                   -- A/B/C/D
    motivation_signals TEXT,                   -- JSON array of signal keys
    arv_est            REAL,
    repair_est         REAL,
    mao_low            REAL,
    mao_high           REAL,
    equity_est         REAL,
    status             TEXT DEFAULT 'new',     -- house: new/contacted/replied/qualified/contract/assigned/dead/nurture
                                                -- land:  new/researching/offer_made/under_contract/assigned/sold_by_other/dead/still_available
    ghl_contact_id     TEXT,
    ghl_opportunity_id TEXT,
    comp_price_per_acre REAL,                  -- land underwriting
    offer_amount       REAL,
    contract_date       TEXT,
    closed_or_assigned_date TEXT,
    notes              TEXT,
    created_at         TEXT DEFAULT (datetime('now')),
    updated_at         TEXT DEFAULT (datetime('now'))
);

-- ============================ CONTACTS (enrichment) ============================
CREATE TABLE IF NOT EXISTS contacts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id     INTEGER REFERENCES owners(id) ON DELETE CASCADE,
    kind         TEXT,                          -- 'phone' | 'email'
    value        TEXT,
    source       TEXT,                          -- where it came from (manual / people-search)
    confidence   TEXT,                          -- high/med/low
    verified     INTEGER DEFAULT 0,
    UNIQUE(owner_id, kind, value)
);

-- ============================ BUYERS (disposition side) ============================
CREATE TABLE IF NOT EXISTS buyers (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_name    TEXT,
    principals     TEXT,                        -- JSON: managers/registered agent from Sunbiz
    phone          TEXT,
    email          TEXT,
    mailing_address TEXT,
    purchases_12mo INTEGER DEFAULT 0,
    purchases_24mo INTEGER DEFAULT 0,
    avg_price      REAL,
    min_price      REAL,
    max_price      REAL,
    zips           TEXT,                        -- JSON array (their buy box)
    property_types TEXT,                        -- JSON array
    strategy       TEXT,                        -- 'flip' | 'buy_hold' | 'unknown'
    last_purchase  TEXT,
    ghl_contact_id TEXT,
    created_at     TEXT DEFAULT (datetime('now')),
    UNIQUE(entity_name)
);

CREATE TABLE IF NOT EXISTS buyer_purchases (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    buyer_id     INTEGER REFERENCES buyers(id) ON DELETE CASCADE,
    parcel_id    TEXT,
    sale_date    TEXT,
    sale_price   REAL,
    is_cash      INTEGER,                       -- deed w/ no concurrent mortgage
    doc_type     TEXT,                          -- WD / SWD / QCD ...
    UNIQUE(buyer_id, parcel_id, sale_date)
);

-- ============================ SUPPRESSION (compliance) ============================
CREATE TABLE IF NOT EXISTS suppression (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    value        TEXT UNIQUE,                   -- phone or email opted out
    kind         TEXT,
    reason       TEXT,
    created_at   TEXT DEFAULT (datetime('now'))
);

-- ============================ AUDIT LOG ============================
CREATE TABLE IF NOT EXISTS audit_log (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    entity       TEXT,                          -- e.g. 'lead', 'scrape', 'ghl_push'
    entity_id    TEXT,
    action       TEXT,
    detail       TEXT,                          -- JSON
    created_at   TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_leads_tier   ON leads(tier);
CREATE INDEX IF NOT EXISTS idx_leads_status ON leads(status);
CREATE INDEX IF NOT EXISTS idx_signals_pcn  ON distress_signals(parcel_id);
CREATE INDEX IF NOT EXISTS idx_props_zip    ON properties(zip);
CREATE INDEX IF NOT EXISTS idx_buyer_purch  ON buyer_purchases(buyer_id);
-- idx_props_vertical is created in pipeline/db.py's _migrate(), not here: on an
-- already-populated DB the `vertical` column doesn't exist until _migrate() adds it,
-- and this script runs before _migrate() on every connect().
