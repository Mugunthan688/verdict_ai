"""
services/golden_triangle.py
────────────────────────────
Golden Triangle Analysis: Profitability · Liquidity · Leverage

Called by:  api/analysis_api.py  →  calculate_golden_triangle(...)
Calls into: services/score_engine.py  →  calculate_overall_score(...)
"""

from __future__ import annotations
import logging
from typing import Optional

from services.score_engine import calculate_overall_score

logger = logging.getLogger(__name__)


# ── Thresholds (tunable per product/policy) ──────────────────────────────────

# Profitability: EBITDA Margin  (ebitda / pl_sales)
PROFITABILITY_BANDS = [
    (0.20, 100),   # ≥ 20 %  → excellent
    (0.15, 85),    # ≥ 15 %  → strong
    (0.10, 70),    # ≥ 10 %  → adequate
    (0.05, 50),    # ≥  5 %  → weak
    (0.00, 30),    # ≥  0 %  → very weak
]

# Liquidity: Revenue Consistency Ratio  (bank_credits / gst_revenue)
# Ideally close to 1.0; >1.15 or <0.75 raises flags
LIQUIDITY_BANDS = [
    (0.95, 1.05, 100),   # near-perfect match
    (0.90, 1.10, 85),
    (0.80, 1.15, 70),
    (0.75, 1.20, 50),
]
LIQUIDITY_DEFAULT_LOW = 30

# Leverage: Debt-Service Coverage  (ebitda / interest_expense)
# and Debt-to-Revenue  (total_debt / gst_revenue)
DSCR_BANDS = [
    (3.0, 100),
    (2.0, 80),
    (1.5, 65),
    (1.0, 45),
    (0.0, 20),
]

DEBT_REVENUE_PENALTY = [   # penalty if total_debt / gst_revenue is high
    (2.0, 20),   # ratio > 2× → deduct 20 pts
    (1.5, 12),
    (1.0, 5),
]


# ── Helper: score from banded table ──────────────────────────────────────────

def _band_score(value: float, bands: list[tuple]) -> int:
    """Return score from a descending threshold band table [(threshold, score), ...]."""
    for threshold, score in bands:
        if value >= threshold:
            return score
    return 0


def _liquidity_score_from_ratio(ratio: float) -> int:
    for low, high, score in LIQUIDITY_BANDS:
        if low <= ratio <= high:
            return score
    return LIQUIDITY_DEFAULT_LOW


# ── Profitability ─────────────────────────────────────────────────────────────

def _calc_profitability(
    ebitda: Optional[float],
    pl_sales: float,
    gst_revenue: float,
) -> tuple[int, dict]:
    """
    Primary metric : EBITDA Margin = ebitda / pl_sales
    Fallback metric: Revenue Quality = pl_sales / gst_revenue  (if ebitda missing)
    """
    details: dict = {}

    if ebitda and pl_sales and pl_sales > 0:
        ebitda_margin = ebitda / pl_sales
        score = _band_score(ebitda_margin, PROFITABILITY_BANDS)
        details = {
            "metric": "ebitda_margin",
            "ebitda": ebitda,
            "pl_sales": pl_sales,
            "ebitda_margin_pct": round(ebitda_margin * 100, 2),
        }
    elif pl_sales and gst_revenue and gst_revenue > 0:
        rev_quality = pl_sales / gst_revenue
        score = _band_score(rev_quality, PROFITABILITY_BANDS)
        details = {
            "metric": "revenue_quality_fallback",
            "pl_sales": pl_sales,
            "gst_revenue": gst_revenue,
            "revenue_quality_ratio": round(rev_quality, 4),
        }
    else:
        score = 0
        details = {"metric": "insufficient_data"}

    return score, details


# ── Liquidity ─────────────────────────────────────────────────────────────────

def _calc_liquidity(
    bank_credits: float,
    gst_revenue: float,
    pl_sales: float,
) -> tuple[int, dict]:
    """
    Revenue Consistency Ratio = bank_credits / gst_revenue
    Measures whether money flowing through the bank aligns with declared GST turnover.
    A ratio near 1.0 is ideal; large divergence signals diversion or under-reporting.
    """
    details: dict = {}

    if gst_revenue and gst_revenue > 0:
        ratio = bank_credits / gst_revenue
        score = _liquidity_score_from_ratio(ratio)

        # Secondary check: pl_sales vs gst_revenue divergence
        if pl_sales and gst_revenue > 0:
            pl_gst_gap_pct = abs(pl_sales - gst_revenue) / gst_revenue * 100
            if pl_gst_gap_pct > 20:
                score = max(0, score - 15)   # penalise large P&L ↔ GST gap

        details = {
            "metric": "revenue_consistency_ratio",
            "bank_credits": bank_credits,
            "gst_revenue": gst_revenue,
            "ratio": round(ratio, 4),
            "pl_gst_gap_pct": round(
                abs(pl_sales - gst_revenue) / gst_revenue * 100, 2
            ) if pl_sales and gst_revenue else None,
        }
    else:
        score = 0
        details = {"metric": "insufficient_data"}

    return score, details


# ── Leverage ──────────────────────────────────────────────────────────────────

def _calc_leverage(
    ebitda: Optional[float],
    total_debt: Optional[float],
    interest_expense: Optional[float],
    gst_revenue: float,
) -> tuple[int, dict]:
    """
    Primary  : DSCR = ebitda / interest_expense
    Secondary: Debt-to-Revenue = total_debt / gst_revenue  (penalty applied)
    """
    details: dict = {}
    score = 50   # neutral default when data is missing

    if ebitda and interest_expense and interest_expense > 0:
        dscr = ebitda / interest_expense
        score = _band_score(dscr, DSCR_BANDS)
        details["dscr"] = round(dscr, 2)
    else:
        details["dscr"] = None

    if total_debt and gst_revenue and gst_revenue > 0:
        debt_rev_ratio = total_debt / gst_revenue
        details["debt_to_revenue_ratio"] = round(debt_rev_ratio, 4)
        for threshold, penalty in DEBT_REVENUE_PENALTY:
            if debt_rev_ratio > threshold:
                score = max(0, score - penalty)
                details["debt_revenue_penalty"] = penalty
                break
    else:
        details["debt_to_revenue_ratio"] = None

    details["metric"] = "dscr_and_debt_revenue"
    return score, details


# ── Verdict label ─────────────────────────────────────────────────────────────

def _verdict_label(overall: int) -> str:
    if overall >= 80:
        return "STRONG — Low Credit Risk"
    if overall >= 65:
        return "MODERATE — Acceptable Risk with Monitoring"
    if overall >= 50:
        return "CAUTION — Elevated Risk, Due Diligence Required"
    if overall >= 35:
        return "WEAK — High Risk, Seek Additional Collateral"
    return "CRITICAL — Do Not Lend Without Deep Investigation"


# ── Public API ────────────────────────────────────────────────────────────────

def calculate_golden_triangle(
    gst_revenue: float,
    bank_credits: float,
    pl_sales: float,
    ebitda: Optional[float] = None,
    total_debt: Optional[float] = None,
    interest_expense: Optional[float] = None,
) -> dict:
    """
    Entry point called by analysis_api.py.

    Parameters
    ----------
    gst_revenue       : Total GST turnover declared (INR)
    bank_credits      : Total bank credits from statement (INR)
    pl_sales          : Net sales from P&L (INR)
    ebitda            : EBITDA from P&L (INR, optional)
    total_debt        : Total outstanding debt (INR, optional)
    interest_expense  : Interest/finance charges paid (INR, optional)

    Returns
    -------
    dict with keys:
        profitability_score, liquidity_score, leverage_score,
        overall_score, verdict, details
    """
    logger.info(
        "Golden Triangle — inputs: gst=%.0f bank=%.0f pl=%.0f ebitda=%s debt=%s interest=%s",
        gst_revenue, bank_credits, pl_sales, ebitda, total_debt, interest_expense,
    )

    # ── Individual pillar scores ──────────────────────────────────────────────
    profitability_score, prof_detail = _calc_profitability(ebitda, pl_sales, gst_revenue)
    liquidity_score, liq_detail = _calc_liquidity(bank_credits, gst_revenue, pl_sales)
    leverage_score, lev_detail = _calc_leverage(ebitda, total_debt, interest_expense, gst_revenue)

    # ── Overall score via score_engine ────────────────────────────────────────
    overall_score: int = calculate_overall_score(
        profitability_score=profitability_score,
        liquidity_score=liquidity_score,
        leverage_score=leverage_score,
    )

    verdict: str = _verdict_label(overall_score)

    logger.info(
        "Golden Triangle — scores: P=%d L=%d Lev=%d Overall=%d | %s",
        profitability_score, liquidity_score, leverage_score, overall_score, verdict,
    )

    return {
        "profitability_score": profitability_score,
        "liquidity_score": liquidity_score,
        "leverage_score": leverage_score,
        "overall_score": overall_score,
        "verdict": verdict,
        "details": {
            "profitability": prof_detail,
            "liquidity": liq_detail,
            "leverage": lev_detail,
        },
    }