"""
services/score_engine.py
─────────────────────────
Central scoring engine.

Called by: services/golden_triangle.py  →  calculate_overall_score(...)
           (and optionally by other services for composite scoring)
"""

from __future__ import annotations
import logging

logger = logging.getLogger(__name__)


# ── Pillar weights (must sum to 1.0) ─────────────────────────────────────────
WEIGHTS = {
    "profitability": 0.40,   # earnings quality matters most for credit
    "liquidity":     0.35,   # cash-flow consistency
    "leverage":      0.25,   # debt serviceability
}


def calculate_overall_score(
    profitability_score: int,
    liquidity_score: int,
    leverage_score: int,
) -> int:
    """
    Weighted composite score across the three Golden Triangle pillars.

    Parameters
    ----------
    profitability_score : 0–100
    liquidity_score     : 0–100
    leverage_score      : 0–100

    Returns
    -------
    overall_score : int  (0–100, rounded)
    """
    # Clamp inputs to valid range
    p = max(0, min(100, profitability_score))
    l = max(0, min(100, liquidity_score))
    lev = max(0, min(100, leverage_score))

    overall = (
        p   * WEIGHTS["profitability"]
        + l   * WEIGHTS["liquidity"]
        + lev * WEIGHTS["leverage"]
    )

    score = round(overall)

    logger.debug(
        "Score Engine — P=%d(×%.2f) L=%d(×%.2f) Lev=%d(×%.2f) → Overall=%d",
        p, WEIGHTS["profitability"],
        l, WEIGHTS["liquidity"],
        lev, WEIGHTS["leverage"],
        score,
    )

    return score