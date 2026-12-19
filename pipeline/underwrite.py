"""Wholesale underwriting — the deal math that makes a lead 'qualified'.

MAO (Max Allowable Offer) = ARV * arv_pct - repair_est - assignment_fee
A motivated seller with no spread is not a lead. This module decides 'spread'.
"""
from __future__ import annotations

from dataclasses import dataclass

DEFAULT_ARV_PCT = 0.70
DEFAULT_ASSIGNMENT_FEE = 10_000.0


@dataclass
class Underwrite:
    arv: float
    repair_est: float
    assignment_fee: float
    arv_pct: float
    mao: float
    spread_ok: bool
    equity_est: float | None = None
    equity_pct: float | None = None


def mao(arv: float, repair_est: float, assignment_fee: float = DEFAULT_ASSIGNMENT_FEE,
        arv_pct: float = DEFAULT_ARV_PCT) -> float:
    """Max allowable offer to the seller."""
    return round(arv * arv_pct - repair_est - assignment_fee, 2)


def equity_estimate(market_value: float, est_liens: float = 0.0):
    """Rough equity from value minus estimated liens/mortgage."""
    eq = market_value - est_liens
    pct = round(eq / market_value, 3) if market_value else 0.0
    return round(eq, 2), pct


def underwrite(arv: float, repair_est: float = 0.0,
               assignment_fee: float = DEFAULT_ASSIGNMENT_FEE,
               arv_pct: float = DEFAULT_ARV_PCT,
               asking: float | None = None,
               market_value: float | None = None,
               est_liens: float = 0.0) -> Underwrite:
    """Full underwrite. spread_ok = positive MAO and (asking <= MAO if known)."""
    m = mao(arv, repair_est, assignment_fee, arv_pct)
    spread_ok = m > 0 and (asking is None or asking <= m)
    eq = eqpct = None
    if market_value is not None:
        eq, eqpct = equity_estimate(market_value, est_liens)
    return Underwrite(arv, repair_est, assignment_fee, arv_pct, m, spread_ok, eq, eqpct)


if __name__ == "__main__":  # quick manual demo
    u = underwrite(arv=300_000, repair_est=40_000, assignment_fee=10_000,
                   asking=180_000, market_value=280_000, est_liens=90_000)
    print(f"ARV $300k, repairs $40k, fee $10k -> MAO ${u.mao:,.0f}")
    print(f"asking $180k -> spread_ok={u.spread_ok}")
    print(f"equity ${u.equity_est:,.0f} ({u.equity_pct:.0%})")
