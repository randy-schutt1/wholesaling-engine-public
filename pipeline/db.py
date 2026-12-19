"""SQLite helpers — connect/init + idempotent upserts. Shared by scrapers + pipeline."""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = ROOT / "db" / "schema.sql"
DEFAULT_DB = ROOT / "data" / "wholesaling.db"


NEW_PROPERTY_COLUMNS = {
    "vertical": "TEXT DEFAULT 'house'", "acres": "REAL", "zoning": "TEXT",
    "road_access": "TEXT", "utilities": "TEXT", "flood_zone": "TEXT",
    "buildable": "INTEGER", "subdivision_name": "TEXT", "plat_book_page": "TEXT",
    "tax_delinquent_amount": "REAL", "hoa_delinquent": "INTEGER", "hoa_poa_name": "TEXT",
}
NEW_LEAD_COLUMNS = {
    "comp_price_per_acre": "REAL", "offer_amount": "REAL",
    "contract_date": "TEXT", "closed_or_assigned_date": "TEXT",
    "lead_intensity": "REAL",
}


def _migrate_owners_unique_constraint(conn: sqlite3.Connection) -> None:
    """One-time fix: the original owners table had UNIQUE(parcel_id, first_name,
    last_name, entity_name). SQL NULL != NULL means that never deduped individual
    owners (entity_name is always NULL for them) -- every re-scrape silently added a
    duplicate row. Rebuilds the table with the correct UNIQUE(parcel_id), keeping the
    most-recently-added row per parcel. No-ops once already migrated."""
    row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='owners'"
    ).fetchone()
    if not row or row[0] is None or "first_name, last_name, entity_name" not in row[0]:
        return  # fresh DB (already has the correct constraint) or already migrated

    conn.executescript("""
        CREATE TABLE owners_new (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            parcel_id        TEXT REFERENCES properties(parcel_id) ON DELETE CASCADE,
            first_name       TEXT,
            last_name        TEXT,
            entity_name      TEXT,
            mailing_address  TEXT,
            mailing_city     TEXT,
            mailing_state    TEXT,
            mailing_zip      TEXT,
            owner_occupied   INTEGER,
            absentee_owner   INTEGER,
            out_of_state     INTEGER,
            source           TEXT,
            UNIQUE(parcel_id)
        );
        INSERT INTO owners_new
        SELECT id, parcel_id, first_name, last_name, entity_name, mailing_address,
               mailing_city, mailing_state, mailing_zip, owner_occupied,
               absentee_owner, out_of_state, source
        FROM owners
        WHERE id IN (SELECT MAX(id) FROM owners GROUP BY parcel_id);
        DROP TABLE owners;
        ALTER TABLE owners_new RENAME TO owners;
    """)
    conn.commit()


def _migrate(conn: sqlite3.Connection) -> None:
    """Idempotent: adds any column from NEW_*_COLUMNS missing on an already-populated
    DB. CREATE TABLE IF NOT EXISTS in schema.sql only covers fresh DBs."""
    _migrate_owners_unique_constraint(conn)
    for table, cols in (("properties", NEW_PROPERTY_COLUMNS), ("leads", NEW_LEAD_COLUMNS)):
        existing = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
        for col, decl in cols.items():
            if col not in existing:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {decl}")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_props_vertical ON properties(vertical)")
    conn.commit()


def connect(db_path: str | os.PathLike | None = None) -> sqlite3.Connection:
    path = Path(db_path or os.environ.get("DB_PATH", DEFAULT_DB))
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA.read_text())
    conn.commit()
    _migrate(conn)
    return conn


def upsert_property(conn: sqlite3.Connection, p: dict) -> None:
    cols = ["parcel_id", "address", "city", "state", "zip", "property_type", "year_built",
            "market_value", "assessed_value", "last_sale_date", "last_sale_price",
            "homestead", "source", "source_updated_at",
            "vertical", "acres", "zoning", "road_access", "utilities", "flood_zone",
            "buildable", "subdivision_name", "plat_book_page", "tax_delinquent_amount",
            "hoa_delinquent", "hoa_poa_name"]
    vals = [(p.get("vertical") or "house") if c == "vertical" else p.get(c) for c in cols]
    placeholders = ",".join("?" * len(cols))
    updates = ",".join(f"{c}=excluded.{c}" for c in cols if c != "parcel_id")
    conn.execute(
        f"INSERT INTO properties ({','.join(cols)}) VALUES ({placeholders}) "
        f"ON CONFLICT(parcel_id) DO UPDATE SET {updates}, updated_at=datetime('now')",
        vals,
    )


def upsert_owner(conn: sqlite3.Connection, o: dict) -> None:
    cols = ["parcel_id", "first_name", "last_name", "entity_name", "mailing_address",
            "mailing_city", "mailing_state", "mailing_zip", "owner_occupied",
            "absentee_owner", "out_of_state", "source"]
    vals = [o.get(c) for c in cols]
    placeholders = ",".join("?" * len(cols))
    updates = ",".join(f"{c}=excluded.{c}" for c in cols if c != "parcel_id")
    conn.execute(
        f"INSERT INTO owners ({','.join(cols)}) VALUES ({placeholders}) "
        f"ON CONFLICT(parcel_id) DO UPDATE SET {updates}",
        vals,
    )


def add_signal(conn, parcel_id, signal_type, detail=None, source=None, url=None) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO distress_signals (parcel_id, signal_type, detail, source, source_url) "
        "VALUES (?,?,?,?,?)",
        (parcel_id, signal_type, detail, source, url),
    )


def checkpoint(conn: sqlite3.Connection) -> None:
    """Flush WAL data into the main .db file. Call before any process that reads the
    file directly (e.g. `git add data/wholesaling.db`) -- in WAL mode, recent writes
    can sit in a separate -wal file until checkpointed, so the .db file alone may be
    stale without this."""
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")


def signals_for(conn, parcel_id) -> list[str]:
    rows = conn.execute(
        "SELECT DISTINCT signal_type FROM distress_signals WHERE parcel_id=?", (parcel_id,)
    ).fetchall()
    return [r[0] for r in rows]
