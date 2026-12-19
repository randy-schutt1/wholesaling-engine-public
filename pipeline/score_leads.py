"""Score every property that has signals, write leads, and print a shortlist report.

Vertical-aware: house leads use config/scoring.yaml + the existing ARV*0.70 model
(computed elsewhere / demoed in pipeline/run.py); land leads use
config/scoring_land.yaml + comps-based underwriting (pipeline/land_comps.py) — money
signals (high_equity, spread_meets_70_rule) for land are DERIVED here (from comps)
and persisted to distress_signals before scoring, since the land scraper has no way
to know a parcel's spread at load time.
"""
from __future__ import annotations

import json
import os

from pipeline.db import connect, signals_for, add_signal
from pipeline.scoring import load_config_for_vertical, score_lead, lead_intensity
from pipeline.underwrite import underwrite
from pipeline.land_comps import comp_arv_for_parcel

LAND_ARV_PCT = float(os.environ.get("LAND_DEFAULT_ARV_PCT", 0.85))
LAND_ASSIGNMENT_FEE = float(os.environ.get("LAND_DEFAULT_ASSIGNMENT_FEE", 3500))
LAND_CONSERVATIVE_ARV_PCT = max(0.60, LAND_ARV_PCT - 0.15)
HIGH_EQUITY_RATIO = 0.5  # market_value / arv_est <= this -> basis is well below comp value


def _derive_land_money_signals(conn, pcn: str) -> dict | None:
    """Compute comps-based ARV/MAO for a land parcel and persist high_equity /
    spread_meets_70_rule signals when the numbers support them. Returns the
    underwriting dict (or None if no comps exist yet) for use in the leads row.

    Always clears any land_comps-derived signals from a prior run first: each
    add_signal() 'detail' embeds the computed dollar amount, so a naive re-run would
    otherwise just ACCUMULATE new rows rather than replacing a stale/wrong prior
    computation -- the signal set must reflect the CURRENT best estimate, not every
    estimate ever computed."""
    conn.execute(
        "DELETE FROM distress_signals WHERE parcel_id=? AND source='land_comps' "
        "AND signal_type IN ('high_equity','spread_meets_70_rule')", (pcn,)
    )
    comp = comp_arv_for_parcel(conn, pcn)
    if not comp:
        return None
    arv_est = comp["arv"]
    row = conn.execute("SELECT market_value FROM properties WHERE parcel_id=?", (pcn,)).fetchone()
    market_value = row["market_value"] if row else None

    u_high = underwrite(arv=arv_est, repair_est=0, assignment_fee=LAND_ASSIGNMENT_FEE,
                        arv_pct=LAND_ARV_PCT)
    u_low = underwrite(arv=arv_est, repair_est=0, assignment_fee=LAND_ASSIGNMENT_FEE,
                       arv_pct=LAND_CONSERVATIVE_ARV_PCT)

    if u_high.mao > 0:
        add_signal(conn, pcn, "spread_meets_70_rule",
                  detail=f"MAO ${u_high.mao:,.0f} @ {LAND_ARV_PCT:.0%} of comp ARV",
                  source="land_comps")
    if market_value and market_value / arv_est <= HIGH_EQUITY_RATIO:
        add_signal(conn, pcn, "high_equity",
                  detail=f"assessed ${market_value:,.0f} vs comp ARV ${arv_est:,.0f}",
                  source="land_comps")

    return {
        "arv_est": arv_est, "comp_price_per_acre": comp["price_per_acre"],
        "mao_low": u_low.mao, "mao_high": u_high.mao,
        "equity_est": arv_est,  # legacy small lots are typically owned free-and-clear
        "comp_sample_size": comp["sample_size"],
    }


def score_all(db_path: str | None = None, vertical: str | None = None) -> dict:
    conn = connect(db_path)
    verticals = [vertical] if vertical else ["house", "land"]
    counts = {"A": 0, "B": 0, "C": 0, "D": 0}
    for v in verticals:
        cfg = load_config_for_vertical(v)
        parcels = [r[0] for r in conn.execute(
            "SELECT DISTINCT ds.parcel_id FROM distress_signals ds "
            "JOIN properties p ON p.parcel_id = ds.parcel_id WHERE p.vertical = ?", (v,)
        ).fetchall()]

        for pcn in parcels:
            underwrite_vals = _derive_land_money_signals(conn, pcn) if v == "land" else None
            sig = signals_for(conn, pcn)  # re-fetch: may include signals just added above
            res = score_lead(sig, cfg)

            uv = underwrite_vals or {}
            tax_row = conn.execute(
                "SELECT tax_delinquent_amount FROM properties WHERE parcel_id=?", (pcn,)
            ).fetchone()
            tax_amt = tax_row["tax_delinquent_amount"] if tax_row else None
            intensity = lead_intensity(sig, config=cfg, tax_delinquent_amount=tax_amt,
                                       mao_high=uv.get("mao_high"),
                                       comp_sample_size=uv.get("comp_sample_size"))

            if v == "land":
                # Overwrite directly (no COALESCE-to-old-value): a re-run's comps
                # result is the current best estimate, including when it drops back
                # to NULL because comps are no longer considered reliable.
                conn.execute(
                    "INSERT INTO leads (parcel_id, lead_score, lead_intensity, tier, "
                    "motivation_signals, status, arv_est, comp_price_per_acre, mao_low, "
                    "mao_high, equity_est) VALUES (?,?,?,?,?, 'new', ?,?,?,?,?) "
                    "ON CONFLICT(parcel_id) DO UPDATE SET lead_score=excluded.lead_score, "
                    "lead_intensity=excluded.lead_intensity, tier=excluded.tier, "
                    "motivation_signals=excluded.motivation_signals, "
                    "arv_est=excluded.arv_est, comp_price_per_acre=excluded.comp_price_per_acre, "
                    "mao_low=excluded.mao_low, mao_high=excluded.mao_high, "
                    "equity_est=excluded.equity_est, updated_at=datetime('now')",
                    (pcn, res.score, intensity, res.tier, json.dumps(sig),
                     uv.get("arv_est"), uv.get("comp_price_per_acre"),
                     uv.get("mao_low"), uv.get("mao_high"), uv.get("equity_est")),
                )
            else:
                # House verticals don't compute comps/underwriting here -- leave those
                # fields untouched; intensity still reflects available signals (e.g.
                # tax_delinquent) even without a comps-based MAO.
                conn.execute(
                    "INSERT INTO leads (parcel_id, lead_score, lead_intensity, tier, "
                    "motivation_signals, status) VALUES (?,?,?,?,?, 'new') "
                    "ON CONFLICT(parcel_id) DO UPDATE SET lead_score=excluded.lead_score, "
                    "lead_intensity=excluded.lead_intensity, tier=excluded.tier, "
                    "motivation_signals=excluded.motivation_signals, updated_at=datetime('now')",
                    (pcn, res.score, intensity, res.tier, json.dumps(sig)),
                )
            counts[res.tier] += 1
    conn.commit()
    return _report(conn, counts)


def _report(conn, counts) -> dict:
    print("\n=== Lead tiers (all verticals) ===")
    for t in ("A", "B", "C", "D"):
        print(f"  {t}: {counts[t]}")

    print("\n=== Signal coverage ===")
    for row in conn.execute(
        "SELECT signal_type, COUNT(*) c FROM distress_signals GROUP BY signal_type ORDER BY c DESC"):
        print(f"  {row[0]:<32} {row[1]}")

    for vertical in ("house", "land"):
        print(f"\n=== Top {vertical} candidates (by lead intensity) ===")
        extra_cols = ", p.acres, l.comp_price_per_acre, l.mao_low, l.mao_high" if vertical == "land" else ", '' , NULL, NULL, NULL"
        rows = conn.execute(
            "SELECT l.lead_score, l.tier, p.address, p.city, p.market_value, "
            "       COALESCE(o.entity_name, TRIM(COALESCE(o.last_name,'')||' '||COALESCE(o.first_name,''))) owner, "
            "       l.motivation_signals, l.lead_intensity" + extra_cols + " "
            "FROM leads l JOIN properties p ON p.parcel_id=l.parcel_id "
            "LEFT JOIN owners o ON o.parcel_id=l.parcel_id "
            "WHERE l.tier IN ('A','B','C') AND p.vertical=? "
            "ORDER BY l.lead_intensity DESC, l.lead_score DESC LIMIT 15", (vertical,)).fetchall()
        for r in rows:
            sigs = ",".join(json.loads(r[6]))
            mv = f"${r[4]:,.0f}" if r[4] else "n/a"
            intensity = r[7]
            line = (f"  [{r[1]}] score={r[0]:>3} intensity={intensity:>5.1f}  "
                    f"{(r[2] or '')[:26]:<26} {(r[3] or '')[:12]:<12} "
                    f"{mv:>10}  {(r[5] or '')[:20]:<20}")
            if vertical == "land" and r[8] is not None:
                line += f"  {r[8]:.2f}ac  mao ${r[10] or 0:,.0f}-${r[11] or 0:,.0f}"
            line += f" [{sigs}]"
            print(line)
    conn.close()
    return counts


if __name__ == "__main__":
    score_all()
