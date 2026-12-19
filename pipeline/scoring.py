"""Deterministic lead scoring. Reads config/scoring.yaml.

The model NEVER invents a score — it can only report which signals are present.
This module turns a set of present signal keys into (score, tier, reasons).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

import yaml

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "scoring.yaml"
LAND_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "scoring_land.yaml"
CONFIG_PATHS = {"house": CONFIG_PATH, "land": LAND_CONFIG_PATH}

# Money signals live in config['signals'] but are treated specially for stacking.
# Both scoring.yaml and scoring_land.yaml use these exact key names, computed
# differently underneath (ARV*0.70 vs. land comps) — see pipeline/underwrite.py
# and pipeline/land_comps.py.
MONEY_KEYS = {"high_equity", "spread_meets_70_rule"}


@dataclass
class ScoreResult:
    score: int
    tier: str
    reasons: list[str] = field(default_factory=list)
    excluded: bool = False
    exclude_reason: str | None = None


def load_config(path=CONFIG_PATH) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def load_config_for_vertical(vertical: str) -> dict:
    """vertical: 'house' | 'land'. Unknown verticals fall back to the house config."""
    return load_config(CONFIG_PATHS.get(vertical, CONFIG_PATH))


def _weights(config: dict) -> dict:
    w = {k: v["weight"] for k, v in config.get("signals", {}).items()}
    w.update({k: v["weight"] for k, v in config.get("disqualifiers", {}).items()})
    return w


def _motivation_keys(config: dict) -> set:
    return set(config.get("signals", {})) - MONEY_KEYS


def _tier_for(score: int, config: dict) -> str:
    # tiers sorted by their min threshold, descending
    tiers = sorted(config["tiers"].items(), key=lambda kv: kv[1]["min"], reverse=True)
    for name, spec in tiers:
        if score >= spec["min"]:
            return name
    return tiers[-1][0]


def score_lead(signals: Iterable[str], config: dict | None = None) -> ScoreResult:
    """Score a lead from the set of present signal keys (matching scoring.yaml)."""
    config = config or load_config()
    present = set(signals)

    # Hard excludes short-circuit to D / excluded.
    for ex in config.get("hard_excludes", []):
        if ex in present:
            return ScoreResult(0, "D", [f"hard exclude: {ex}"], True, ex)

    weights = _weights(config)
    reasons: list[str] = []
    total = 0
    for key in sorted(present):
        if key in weights:
            total += weights[key]
            reasons.append(f"{key} {weights[key]:+d}")
        else:
            reasons.append(f"{key} (unknown signal, 0)")

    score = max(0, min(100, total))
    tier = _tier_for(score, config)

    # Stacking gate: A-tier requires a money signal + min motivation signals.
    stacking = config.get("stacking", {})
    if tier == "A":
        money_present = bool(present & MONEY_KEYS)
        motivation_count = len(present & _motivation_keys(config))
        min_motiv = stacking.get("min_motivation_signals_for_A", 0)
        if stacking.get("require_money_signal_for_A") and not money_present:
            tier = "B"
            reasons.append("A->B: no money signal (stacking gate)")
        elif motivation_count < min_motiv:
            tier = "B"
            reasons.append(f"A->B: <{min_motiv} motivation signals (stacking gate)")

    return ScoreResult(score, tier, reasons)


def lead_intensity(signals: Iterable[str], config: dict | None = None,
                   tax_delinquent_amount: float | None = None,
                   mao_high: float | None = None, comp_sample_size: int | None = None) -> float:
    """A within-tier ranking score. `score_lead()`'s score plateaus at 100, so most
    A-tier leads tie -- this differentiates them by how STRONG the case for a sale
    actually is, not just whether it clears the A-tier bar. Not used for tiering,
    only for sort order (e.g. which A-tier lead to mail/call first).

    Weights are deliberately simple and tunable, not a fitted model:
    - more stacked TRUE motivation signals = more independent reasons to sell.
      Disqualifier-type signals (e.g. corporate_institutional -- churches, LLCs,
      land-bank holders are less likely to be emotionally motivated sellers) are
      EXCLUDED from this count, not rewarded -- they already pull the base score
      down; counting them here too would rank a church's 5th land-bank lot above an
      actual distressed individual owner, backwards from the whole thesis.
    - probate is the single strongest "must resolve this" signal
    - larger tax-delinquent $ = more urgent (log-scaled: $50 vs $5,000 matters more
      than $5,000 vs $10,000)
    - more comps behind the MAO = more confidence the number is real, worth acting on
    - bigger deal size = more worth the outreach effort (log-scaled, capped)
    """
    config = config or load_config()
    present = set(signals)
    disqualifier_keys = set(config.get("disqualifiers", {}))
    true_motivation = present - MONEY_KEYS - disqualifier_keys
    score = len(true_motivation) * 10.0

    if "probate_inherited" in present:
        score += 25.0
    if tax_delinquent_amount:
        score += min(30.0, math.log1p(tax_delinquent_amount) * 3.0)
    if comp_sample_size:
        score += min(15.0, float(comp_sample_size))
    if mao_high and mao_high > 0:  # negative/zero MAO = no real spread, no bonus
        score += min(20.0, math.log1p(mao_high))

    return round(score, 1)


if __name__ == "__main__":  # quick manual demo
    cfg = load_config()
    demo = ["absentee_owner", "vacant", "code_violation", "high_equity", "owned_10y_plus"]
    r = score_lead(demo, cfg)
    print(f"signals={demo}")
    print(f"score={r.score} tier={r.tier}")
    for reason in r.reasons:
        print(f"  - {reason}")
