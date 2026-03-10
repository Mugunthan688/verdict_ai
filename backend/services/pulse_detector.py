"""
services/pulse_detector.py
───────────────────────────
Pulse Detector — Operational & Sector Risk Signal Engine

Called by:  api/analysis_api.py  →  detect_pulse(...)
"""

from __future__ import annotations
import logging
from typing import Optional

logger = logging.getLogger(__name__)


# ── Sector benchmark ratios ───────────────────────────────────────────────────
# electricity_cost / gst_revenue expected range per sector
SECTOR_ELECTRICITY_BENCHMARKS: dict[str, tuple[float, float]] = {
    "manufacturing":    (0.03, 0.10),
    "textile":          (0.04, 0.12),
    "steel":            (0.06, 0.15),
    "chemical":         (0.05, 0.13),
    "food_processing":  (0.02, 0.08),
    "trading":          (0.005, 0.02),
    "retail":           (0.01, 0.03),
    "services":         (0.005, 0.02),
    "it":               (0.005, 0.015),
    "construction":     (0.02, 0.07),
    "default":          (0.01, 0.10),
}

# maintenance_capex / gst_revenue expected range per sector
SECTOR_CAPEX_BENCHMARKS: dict[str, tuple[float, float]] = {
    "manufacturing":    (0.02, 0.08),
    "textile":          (0.02, 0.07),
    "steel":            (0.03, 0.10),
    "chemical":         (0.03, 0.09),
    "food_processing":  (0.02, 0.06),
    "trading":          (0.001, 0.01),
    "retail":           (0.005, 0.02),
    "services":         (0.005, 0.02),
    "it":               (0.01, 0.04),
    "construction":     (0.02, 0.08),
    "default":          (0.01, 0.08),
}

# environmental_expense / gst_revenue expected range per sector
SECTOR_ENV_BENCHMARKS: dict[str, tuple[float, float]] = {
    "manufacturing":    (0.005, 0.03),
    "chemical":         (0.01, 0.05),
    "steel":            (0.01, 0.04),
    "textile":          (0.005, 0.025),
    "food_processing":  (0.003, 0.02),
    "trading":          (0.0, 0.005),
    "retail":           (0.0, 0.005),
    "services":         (0.0, 0.003),
    "it":               (0.0, 0.003),
    "construction":     (0.005, 0.02),
    "default":          (0.0, 0.03),
}


# ── Risk level thresholds ─────────────────────────────────────────────────────
RISK_LEVEL_BANDS = [
    (5, "CRITICAL"),
    (3, "HIGH"),
    (2, "MEDIUM"),
    (1, "LOW"),
    (0, "CLEAR"),
]


# ── Helpers ───────────────────────────────────────────────────────────────────

def _normalise_sector(sector: str) -> str:
    return sector.strip().lower().replace(" ", "_").replace("-", "_")


def _get_benchmark(sector: str, table: dict[str, tuple[float, float]]) -> tuple[float, float]:
    return table.get(sector, table["default"])


def _ratio_signal(
    value: float,
    revenue: float,
    low: float,
    high: float,
    label: str,
    too_low_msg: str,
    too_high_msg: str,
) -> Optional[dict]:
    """Return a signal dict if ratio is outside [low, high], else None."""
    if revenue <= 0:
        return None
    ratio = value / revenue
    if ratio < low:
        return {
            "signal": label,
            "severity": "HIGH" if ratio < low * 0.5 else "MEDIUM",
            "message": too_low_msg,
            "observed_ratio": round(ratio, 4),
            "expected_min": low,
            "expected_max": high,
        }
    if ratio > high:
        return {
            "signal": label,
            "severity": "HIGH" if ratio > high * 1.5 else "MEDIUM",
            "message": too_high_msg,
            "observed_ratio": round(ratio, 4),
            "expected_min": low,
            "expected_max": high,
        }
    return None


# ── Individual signal detectors ───────────────────────────────────────────────

def _detect_electricity_signal(
    sector: str,
    electricity_cost: Optional[float],
    gst_revenue: float,
) -> Optional[dict]:
    if electricity_cost is None or gst_revenue <= 0:
        return None
    low, high = _get_benchmark(sector, SECTOR_ELECTRICITY_BENCHMARKS)
    return _ratio_signal(
        value=electricity_cost,
        revenue=gst_revenue,
        low=low,
        high=high,
        label="ELECTRICITY_COST_ANOMALY",
        too_low_msg=(
            "Electricity cost is unusually low for this sector. "
            "Possible under-reporting of operations or ghost activity."
        ),
        too_high_msg=(
            "Electricity cost is unusually high. "
            "Possible inflated expenses or energy-intensive undisclosed operations."
        ),
    )


def _detect_capex_signal(
    sector: str,
    maintenance_capex: Optional[float],
    gst_revenue: float,
) -> Optional[dict]:
    if maintenance_capex is None or gst_revenue <= 0:
        return None
    low, high = _get_benchmark(sector, SECTOR_CAPEX_BENCHMARKS)
    return _ratio_signal(
        value=maintenance_capex,
        revenue=gst_revenue,
        low=low,
        high=high,
        label="MAINTENANCE_CAPEX_ANOMALY",
        too_low_msg=(
            "Maintenance capex is below sector norms. "
            "Under-investment may indicate deferred liabilities or asset stripping."
        ),
        too_high_msg=(
            "Maintenance capex is above sector norms. "
            "Possible expense inflation or undisclosed capital expenditure."
        ),
    )


def _detect_environmental_signal(
    sector: str,
    environmental_expense: Optional[float],
    gst_revenue: float,
) -> Optional[dict]:
    if environmental_expense is None or gst_revenue <= 0:
        return None
    low, high = _get_benchmark(sector, SECTOR_ENV_BENCHMARKS)
    # Only flag if too high (zero env expense in non-regulated sectors is acceptable)
    ratio = environmental_expense / gst_revenue
    if ratio > high:
        return {
            "signal": "ENVIRONMENTAL_EXPENSE_HIGH",
            "severity": "MEDIUM",
            "message": (
                "Environmental expense exceeds sector benchmark. "
                "May indicate regulatory penalties or compliance issues."
            ),
            "observed_ratio": round(ratio, 4),
            "expected_max": high,
        }
    return None


def _detect_revenue_triangulation_signal(
    gst_revenue: float,
    bank_credits: Optional[float] = None,
    pl_sales: Optional[float] = None,
) -> list[dict]:
    """
    Cross-checks GST revenue against bank credits and P&L sales.
    Large divergence is a forensic red flag.
    """
    signals = []

    if bank_credits is not None and gst_revenue > 0:
        gap_pct = abs(bank_credits - gst_revenue) / gst_revenue * 100
        if gap_pct > 30:
            signals.append({
                "signal": "BANK_GST_DIVERGENCE",
                "severity": "HIGH" if gap_pct > 50 else "MEDIUM",
                "message": (
                    f"Bank credits deviate {round(gap_pct, 1)}% from GST revenue. "
                    "Possible fund diversion, unbanked receipts, or revenue manipulation."
                ),
                "bank_credits": bank_credits,
                "gst_revenue": gst_revenue,
                "gap_pct": round(gap_pct, 2),
            })

    if pl_sales is not None and gst_revenue > 0:
        gap_pct = abs(pl_sales - gst_revenue) / gst_revenue * 100
        if gap_pct > 20:
            signals.append({
                "signal": "PL_GST_DIVERGENCE",
                "severity": "HIGH" if gap_pct > 40 else "MEDIUM",
                "message": (
                    f"P&L sales deviate {round(gap_pct, 1)}% from GST revenue. "
                    "Possible dual books, exempted supply mismatch, or misreporting."
                ),
                "pl_sales": pl_sales,
                "gst_revenue": gst_revenue,
                "gap_pct": round(gap_pct, 2),
            })

    return signals


def _detect_zero_expense_signal(
    sector: str,
    electricity_cost: Optional[float],
    maintenance_capex: Optional[float],
    environmental_expense: Optional[float],
) -> Optional[dict]:
    """Flag if all operational cost fields are zero/None for asset-heavy sectors."""
    asset_heavy = {"manufacturing", "steel", "chemical", "textile", "food_processing"}
    if sector not in asset_heavy:
        return None
    all_zero = all(
        v is None or v == 0
        for v in [electricity_cost, maintenance_capex, environmental_expense]
    )
    if all_zero:
        return {
            "signal": "ZERO_OPERATIONAL_EXPENSES",
            "severity": "HIGH",
            "message": (
                "All operational cost fields (electricity, capex, environment) are zero "
                "for an asset-heavy sector. Strongly indicates data suppression or ghost entity."
            ),
        }
    return None


# ── Risk level resolver ───────────────────────────────────────────────────────

def _resolve_risk_level(signals: list[dict]) -> str:
    high_count = sum(1 for s in signals if s.get("severity") == "HIGH")
    total = len(signals)
    # Weight: each HIGH signal counts double
    weighted = high_count * 2 + (total - high_count)
    for threshold, level in RISK_LEVEL_BANDS:
        if weighted >= threshold:
            return level
    return "CLEAR"


# ── Public API ────────────────────────────────────────────────────────────────

def detect_pulse(
    sector: str,
    gst_revenue: float,
    electricity_cost: Optional[float] = None,
    maintenance_capex: Optional[float] = None,
    environmental_expense: Optional[float] = None,
    bank_credits: Optional[float] = None,
    pl_sales: Optional[float] = None,
) -> dict:
    """
    Entry point called by analysis_api.py.

    Parameters
    ----------
    sector               : Business sector string (e.g. 'manufacturing', 'trading')
    gst_revenue          : GST turnover (INR)
    electricity_cost     : Annual electricity expense (INR, optional)
    maintenance_capex    : Annual maintenance capex (INR, optional)
    environmental_expense: Annual environmental/compliance expense (INR, optional)
    bank_credits         : Total bank credits from statement (INR, optional)
    pl_sales             : Net sales from P&L (INR, optional)

    Returns
    -------
    dict with keys:
        risk_signals  : list[dict]
        risk_level    : str   (CLEAR | LOW | MEDIUM | HIGH | CRITICAL)
        signal_count  : int
    """
    sector_key = _normalise_sector(sector)

    logger.info(
        "Pulse Detector — sector=%s gst=%.0f elec=%s capex=%s env=%s",
        sector_key, gst_revenue, electricity_cost, maintenance_capex, environmental_expense,
    )

    risk_signals: list[dict] = []

    # 1. Electricity cost anomaly
    sig = _detect_electricity_signal(sector_key, electricity_cost, gst_revenue)
    if sig:
        risk_signals.append(sig)

    # 2. Maintenance capex anomaly
    sig = _detect_capex_signal(sector_key, maintenance_capex, gst_revenue)
    if sig:
        risk_signals.append(sig)

    # 3. Environmental expense anomaly
    sig = _detect_environmental_signal(sector_key, environmental_expense, gst_revenue)
    if sig:
        risk_signals.append(sig)

    # 4. Revenue triangulation (GST vs Bank vs P&L)
    tri_signals = _detect_revenue_triangulation_signal(
        gst_revenue=gst_revenue,
        bank_credits=bank_credits,
        pl_sales=pl_sales,
    )
    risk_signals.extend(tri_signals)

    # 5. Zero operational expense ghost check
    sig = _detect_zero_expense_signal(
        sector_key, electricity_cost, maintenance_capex, environmental_expense
    )
    if sig:
        risk_signals.append(sig)

    risk_level = _resolve_risk_level(risk_signals)
    signal_count = len(risk_signals)

    logger.info(
        "Pulse Detector — signals=%d risk_level=%s", signal_count, risk_level
    )

    return {
        "risk_signals": risk_signals,
        "risk_level": risk_level,
        "signal_count": signal_count,
    }