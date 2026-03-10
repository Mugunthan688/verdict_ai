"""
services/stress_test.py
────────────────────────
Stress Test Engine — Debt Serviceability & Shock Resilience Analysis

Called by:  api/analysis_api.py  →  run_stress_test(...)
"""

from __future__ import annotations
import logging
from typing import Optional

logger = logging.getLogger(__name__)


# ── Thresholds & Constants ────────────────────────────────────────────────────

# Debt Service Coverage Ratio (DSCR) = EBITDA / Total Debt Obligation
DSCR_THRESHOLDS = [
    (2.50, "STRONG",   "Comfortably services debt even under stress."),
    (1.75, "ADEQUATE", "Debt servicing is manageable under normal conditions."),
    (1.25, "MARGINAL", "Thin coverage; vulnerable to revenue or cost shocks."),
    (1.00, "WEAK",     "Barely covers debt obligations. High default risk."),
    (0.00, "CRITICAL", "Cannot service debt from operating income alone."),
]

# Interest Coverage Ratio (ICR) = EBITDA / Interest Expense
ICR_THRESHOLDS = [
    (4.0, "STRONG",   "Interest easily covered; significant headroom."),
    (2.5, "ADEQUATE", "Interest covered with moderate headroom."),
    (1.5, "MARGINAL", "Limited interest coverage; stress-sensitive."),
    (1.0, "WEAK",     "Interest barely covered. Refinancing risk elevated."),
    (0.0, "CRITICAL", "Operating income insufficient to cover interest."),
]

# Loan-to-EBITDA (Leverage Ratio)
LEVERAGE_THRESHOLDS = [
    (0.0, 2.0,  "LOW",      "Healthy leverage; debt repaid within ~2 years of EBITDA."),
    (2.0, 3.5,  "MODERATE", "Acceptable leverage for most sectors."),
    (3.5, 5.0,  "HIGH",     "Elevated leverage; monitor cash flows closely."),
    (5.0, 8.0,  "VERY HIGH","Debt burden severe; limited financial flexibility."),
    (8.0, 9999, "CRITICAL", "Extremely over-leveraged. Default risk is high."),
]

# Cash Flow Adequacy
CF_THRESHOLDS = [
    (1.5, "STRONG",   "Cash flows comfortably exceed obligations."),
    (1.0, "ADEQUATE", "Cash flows meet obligations with minimal buffer."),
    (0.5, "WEAK",     "Cash flows insufficient; reliant on refinancing."),
    (0.0, "CRITICAL", "Negative or near-zero cash flow. Distress likely."),
]

# Revenue Shock survival bands
SHOCK_SURVIVAL = [
    (70, "RESILIENT",   "Business survives even a severe revenue shock."),
    (50, "STABLE",      "Business survives moderate revenue shock."),
    (30, "VULNERABLE",  "Business struggles under significant revenue decline."),
    (0,  "FRAGILE",     "Business cannot survive even a mild revenue shock."),
]


# ── Helpers ───────────────────────────────────────────────────────────────────

def _rate(value: float, bands: list[tuple]) -> tuple[str, str]:
    """Return (rating, description) from descending threshold bands."""
    for *thresholds, rating, description in bands:
        if len(thresholds) == 1:           # single lower bound
            if value >= thresholds[0]:
                return rating, description
        elif len(thresholds) == 2:         # range [low, high)
            low, high = thresholds
            if low <= value < high:
                return rating, description
    return "CRITICAL", "Insufficient data or extreme values detected."


def _safe_div(numerator: Optional[float], denominator: Optional[float]) -> Optional[float]:
    if numerator is None or denominator is None or denominator == 0:
        return None
    return round(numerator / denominator, 4)


# ── Metric Calculators ────────────────────────────────────────────────────────

def _calc_dscr(ebitda: Optional[float], total_debt: Optional[float]) -> dict:
    dscr = _safe_div(ebitda, total_debt)
    if dscr is None:
        return {"value": None, "rating": "UNAVAILABLE", "description": "Insufficient data."}
    rating, description = _rate(dscr, DSCR_THRESHOLDS)
    return {"value": dscr, "rating": rating, "description": description}


def _calc_icr(ebitda: Optional[float], interest_expense: Optional[float]) -> dict:
    icr = _safe_div(ebitda, interest_expense)
    if icr is None:
        return {"value": None, "rating": "UNAVAILABLE", "description": "Insufficient data."}
    rating, description = _rate(icr, ICR_THRESHOLDS)
    return {"value": icr, "rating": rating, "description": description}


def _calc_leverage_ratio(loan_amount: Optional[float], ebitda: Optional[float]) -> dict:
    ratio = _safe_div(loan_amount, ebitda)
    if ratio is None:
        return {"value": None, "rating": "UNAVAILABLE", "description": "Insufficient data."}
    rating, description = _rate(ratio, LEVERAGE_THRESHOLDS)
    return {"value": ratio, "rating": rating, "description": description}


def _calc_cash_flow_adequacy(
    net_cash_flow: Optional[float],
    interest_expense: Optional[float],
    total_debt: Optional[float],
) -> dict:
    """
    Cash Flow Coverage = net_cash_flow / (interest_expense + estimated principal)
    Estimated annual principal = total_debt / 5 (5-year repayment assumption)
    """
    if net_cash_flow is None:
        return {"value": None, "rating": "UNAVAILABLE", "description": "Net cash flow not provided."}

    annual_obligation = 0.0
    if interest_expense:
        annual_obligation += interest_expense
    if total_debt:
        annual_obligation += total_debt / 5   # assume 5-yr repayment

    if annual_obligation == 0:
        return {"value": None, "rating": "UNAVAILABLE", "description": "No debt obligations provided."}

    ratio = round(net_cash_flow / annual_obligation, 4)
    rating, description = _rate(ratio, CF_THRESHOLDS)
    return {
        "value": ratio,
        "rating": rating,
        "description": description,
        "net_cash_flow": net_cash_flow,
        "estimated_annual_obligation": round(annual_obligation, 2),
    }


def _calc_revenue_shock(
    ebitda: Optional[float],
    interest_expense: Optional[float],
    total_debt: Optional[float],
    revenue_shock_percent: float,
) -> dict:
    """
    Simulate a revenue shock of `revenue_shock_percent`% decline.
    Assumes EBITDA declines proportionally with revenue.
    Checks whether post-shock EBITDA still covers interest + debt service.
    """
    if ebitda is None:
        return {
            "shock_percent": revenue_shock_percent,
            "post_shock_ebitda": None,
            "survival": "UNAVAILABLE",
            "description": "EBITDA not provided for shock simulation.",
        }

    shock_factor = 1 - (revenue_shock_percent / 100)
    post_shock_ebitda = round(ebitda * shock_factor, 2)

    annual_obligation = 0.0
    if interest_expense:
        annual_obligation += interest_expense
    if total_debt:
        annual_obligation += total_debt / 5

    if annual_obligation > 0:
        post_shock_coverage = round(post_shock_ebitda / annual_obligation, 4)
    else:
        post_shock_coverage = None

    # Survival score: what % of obligation is still covered post-shock
    survival_pct = (
        min(100, round((post_shock_ebitda / annual_obligation) * 100, 1))
        if annual_obligation > 0 else 100
    )
    survival_label, survival_desc = _rate(survival_pct, SHOCK_SURVIVAL)

    return {
        "shock_percent": revenue_shock_percent,
        "post_shock_ebitda": post_shock_ebitda,
        "post_shock_coverage_ratio": post_shock_coverage,
        "survival_pct_of_obligation": survival_pct,
        "survival": survival_label,
        "description": survival_desc,
    }


# ── Overall stress verdict ────────────────────────────────────────────────────

_RATING_RANK = {"STRONG": 5, "ADEQUATE": 4, "MODERATE": 3, "LOW": 3,
                "MARGINAL": 2, "WEAK": 2, "HIGH": 2, "VERY HIGH": 1,
                "CRITICAL": 0, "UNAVAILABLE": None}

_RANK_VERDICT = {
    5: ("PASS",        "All stress metrics are healthy. Loan recommended."),
    4: ("PASS",        "Metrics are adequate. Standard covenants apply."),
    3: ("CONDITIONAL", "Moderate stress resilience. Enhanced monitoring required."),
    2: ("WATCH",       "Weak stress metrics. Collateral and covenants mandatory."),
    1: ("REJECT",      "High leverage and poor coverage. Lending not advised."),
    0: ("REJECT",      "Critical stress failure. Do not lend."),
}


def _overall_verdict(dscr: dict, icr: dict, leverage: dict, shock: dict) -> dict:
    ranks = []
    for metric in [dscr, icr, leverage]:
        r = _RATING_RANK.get(metric.get("rating", "UNAVAILABLE"))
        if r is not None:
            ranks.append(r)

    # Shock survival contribution
    shock_survival = shock.get("survival", "UNAVAILABLE")
    shock_map = {"RESILIENT": 5, "STABLE": 4, "VULNERABLE": 2, "FRAGILE": 0}
    sr = shock_map.get(shock_survival)
    if sr is not None:
        ranks.append(sr)

    if not ranks:
        return {"verdict": "UNAVAILABLE", "description": "Insufficient data for stress verdict."}

    avg_rank = round(sum(ranks) / len(ranks))
    avg_rank = max(0, min(5, avg_rank))
    verdict, description = _RANK_VERDICT[avg_rank]
    return {"verdict": verdict, "description": description, "composite_rank": avg_rank}


# ── Public API ────────────────────────────────────────────────────────────────

def run_stress_test(
    ebitda: Optional[float] = None,
    total_debt: Optional[float] = None,
    interest_expense: Optional[float] = None,
    net_cash_flow: Optional[float] = None,
    loan_amount: Optional[float] = None,
    revenue_shock_percent: Optional[float] = 20.0,
) -> dict:
    """
    Entry point called by analysis_api.py.

    Parameters
    ----------
    ebitda                : EBITDA from P&L (INR, optional)
    total_debt            : Total outstanding borrowings (INR, optional)
    interest_expense      : Annual interest / finance charges (INR, optional)
    net_cash_flow         : Net operating cash flow (INR, optional)
    loan_amount           : Loan amount being applied for (INR, optional)
    revenue_shock_percent : % revenue decline to simulate (default 20%)

    Returns
    -------
    dict with keys:
        dscr                  : dict  — Debt Service Coverage Ratio
        interest_coverage     : dict  — Interest Coverage Ratio
        leverage_ratio        : dict  — Loan-to-EBITDA
        cash_flow_adequacy    : dict  — Cash flow vs obligations
        revenue_shock         : dict  — Shock scenario analysis
        overall_verdict       : dict  — Composite stress verdict
    """
    shock_pct = revenue_shock_percent if revenue_shock_percent is not None else 20.0

    logger.info(
        "Stress Test — ebitda=%s debt=%s interest=%s ncf=%s loan=%s shock=%.1f%%",
        ebitda, total_debt, interest_expense, net_cash_flow, loan_amount, shock_pct,
    )

    dscr            = _calc_dscr(ebitda, total_debt)
    icr             = _calc_icr(ebitda, interest_expense)
    leverage        = _calc_leverage_ratio(loan_amount, ebitda)
    cash_flow       = _calc_cash_flow_adequacy(net_cash_flow, interest_expense, total_debt)
    revenue_shock   = _calc_revenue_shock(ebitda, interest_expense, total_debt, shock_pct)
    overall         = _overall_verdict(dscr, icr, leverage, revenue_shock)

    logger.info(
        "Stress Test — DSCR=%s ICR=%s Leverage=%s Shock=%s | Verdict=%s",
        dscr.get("rating"), icr.get("rating"),
        leverage.get("rating"), revenue_shock.get("survival"),
        overall.get("verdict"),
    )

    return {
        "dscr":               dscr,
        "interest_coverage":  icr,
        "leverage_ratio":     leverage,
        "cash_flow_adequacy": cash_flow,
        "revenue_shock":      revenue_shock,
        "overall_verdict":    overall,
    }