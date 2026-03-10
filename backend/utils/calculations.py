"""
utils/calculations.py
──────────────────────
Reusable financial computation helpers.

Pure functions — no FastAPI, no Pydantic, no service dependencies.
Safe to import into any service module.
"""

from __future__ import annotations
import math
import logging
from typing import Optional, Union

logger = logging.getLogger(__name__)

Number = Union[int, float]


# ══════════════════════════════════════════════════════════════════════════════
#  CORE RATIO & PERCENTAGE
# ══════════════════════════════════════════════════════════════════════════════

def calculate_ratio(
    a: Optional[Number],
    b: Optional[Number],
    precision: int = 4,
    default: Optional[float] = None,
) -> Optional[float]:
    """
    Safe division: returns a / b rounded to `precision` decimal places.

    Returns `default` (None by default) if:
        - Either operand is None
        - Denominator is zero
        - Either operand is NaN or Inf

    Parameters
    ----------
    a         : Numerator
    b         : Denominator
    precision : Decimal places to round result (default 4)
    default   : Value to return on invalid input (default None)

    Examples
    --------
    >>> calculate_ratio(180, 720)
    0.25
    >>> calculate_ratio(100, 0)
    None
    >>> calculate_ratio(None, 500)
    None
    """
    if a is None or b is None:
        return default
    try:
        a, b = float(a), float(b)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(a) or not math.isfinite(b):
        return default
    if b == 0:
        return default
    return round(a / b, precision)


def percentage_change(
    old: Optional[Number],
    new: Optional[Number],
    precision: int = 2,
    default: Optional[float] = None,
) -> Optional[float]:
    """
    Percentage change from `old` to `new`.
    Formula: ((new - old) / |old|) × 100

    Returns `default` if old is None, new is None, or old is zero.
    A positive result means growth; negative means decline.

    Parameters
    ----------
    old       : Base / reference value
    new       : Comparison value
    precision : Decimal places to round result (default 2)
    default   : Value to return on invalid input (default None)

    Examples
    --------
    >>> percentage_change(100, 120)
    20.0
    >>> percentage_change(100, 80)
    -20.0
    >>> percentage_change(0, 50)
    None
    """
    if old is None or new is None:
        return default
    try:
        old, new = float(old), float(new)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(old) or not math.isfinite(new):
        return default
    if old == 0:
        return default
    return round(((new - old) / abs(old)) * 100, precision)


# ══════════════════════════════════════════════════════════════════════════════
#  MARGIN CALCULATIONS
# ══════════════════════════════════════════════════════════════════════════════

def gross_margin(
    gross_profit: Optional[Number],
    revenue: Optional[Number],
    precision: int = 2,
) -> Optional[float]:
    """
    Gross Margin % = (gross_profit / revenue) × 100

    Examples
    --------
    >>> gross_margin(300, 1000)
    30.0
    """
    ratio = calculate_ratio(gross_profit, revenue, precision=6)
    return round(ratio * 100, precision) if ratio is not None else None


def ebitda_margin(
    ebitda: Optional[Number],
    revenue: Optional[Number],
    precision: int = 2,
) -> Optional[float]:
    """
    EBITDA Margin % = (ebitda / revenue) × 100

    Examples
    --------
    >>> ebitda_margin(180, 950)
    18.95
    """
    ratio = calculate_ratio(ebitda, revenue, precision=6)
    return round(ratio * 100, precision) if ratio is not None else None


def net_profit_margin(
    net_profit: Optional[Number],
    revenue: Optional[Number],
    precision: int = 2,
) -> Optional[float]:
    """
    Net Profit Margin % = (net_profit / revenue) × 100
    Net profit may be negative (loss); no floor applied.
    """
    ratio = calculate_ratio(net_profit, revenue, precision=6)
    return round(ratio * 100, precision) if ratio is not None else None


# ══════════════════════════════════════════════════════════════════════════════
#  COVERAGE & LEVERAGE RATIOS
# ══════════════════════════════════════════════════════════════════════════════

def debt_service_coverage_ratio(
    ebitda: Optional[Number],
    total_debt_obligation: Optional[Number],
    precision: int = 2,
) -> Optional[float]:
    """
    DSCR = ebitda / total_debt_obligation
    Higher is better. Below 1.0 signals inability to service debt.
    """
    return calculate_ratio(ebitda, total_debt_obligation, precision=precision)


def interest_coverage_ratio(
    ebitda: Optional[Number],
    interest_expense: Optional[Number],
    precision: int = 2,
) -> Optional[float]:
    """
    ICR = ebitda / interest_expense
    Measures ability to cover interest from operating earnings.
    """
    return calculate_ratio(ebitda, interest_expense, precision=precision)


def debt_to_equity_ratio(
    total_debt: Optional[Number],
    net_worth: Optional[Number],
    precision: int = 2,
) -> Optional[float]:
    """
    D/E = total_debt / net_worth
    High ratio indicates financial leverage risk.
    """
    return calculate_ratio(total_debt, net_worth, precision=precision)


def debt_to_revenue_ratio(
    total_debt: Optional[Number],
    revenue: Optional[Number],
    precision: int = 2,
) -> Optional[float]:
    """
    Debt-to-Revenue = total_debt / revenue
    Indicates how many years of revenue needed to repay debt.
    """
    return calculate_ratio(total_debt, revenue, precision=precision)


def current_ratio(
    current_assets: Optional[Number],
    current_liabilities: Optional[Number],
    precision: int = 2,
) -> Optional[float]:
    """
    Current Ratio = current_assets / current_liabilities
    Above 1.5 is generally considered healthy.
    """
    return calculate_ratio(current_assets, current_liabilities, precision=precision)


def quick_ratio(
    current_assets: Optional[Number],
    inventory: Optional[Number],
    current_liabilities: Optional[Number],
    precision: int = 2,
) -> Optional[float]:
    """
    Quick Ratio = (current_assets - inventory) / current_liabilities
    More conservative liquidity measure excluding illiquid stock.
    """
    if current_assets is None or current_liabilities is None:
        return None
    inventory = inventory or 0.0
    liquid = float(current_assets) - float(inventory)
    return calculate_ratio(liquid, current_liabilities, precision=precision)


# ══════════════════════════════════════════════════════════════════════════════
#  REVENUE TRIANGULATION
# ══════════════════════════════════════════════════════════════════════════════

def revenue_consistency_ratio(
    bank_credits: Optional[Number],
    gst_revenue: Optional[Number],
    precision: int = 4,
) -> Optional[float]:
    """
    Revenue Consistency = bank_credits / gst_revenue
    Near 1.0 = healthy alignment.
    Large deviation signals diversion or under-reporting.
    """
    return calculate_ratio(bank_credits, gst_revenue, precision=precision)


def revenue_gap_percent(
    source_a: Optional[Number],
    source_b: Optional[Number],
    precision: int = 2,
) -> Optional[float]:
    """
    Absolute % gap between two revenue sources (e.g. GST vs P&L, GST vs Bank).
    Formula: |source_a - source_b| / source_b × 100

    Returns None if source_b is zero or either value is None.

    Examples
    --------
    >>> revenue_gap_percent(950, 1000)
    5.0
    >>> revenue_gap_percent(600, 1000)
    40.0
    """
    if source_a is None or source_b is None:
        return None
    try:
        a, b = float(source_a), float(source_b)
    except (TypeError, ValueError):
        return None
    if b == 0:
        return None
    return round(abs(a - b) / b * 100, precision)


# ══════════════════════════════════════════════════════════════════════════════
#  STRESS & SHOCK CALCULATIONS
# ══════════════════════════════════════════════════════════════════════════════

def apply_revenue_shock(
    value: Optional[Number],
    shock_percent: float,
    precision: int = 2,
) -> Optional[float]:
    """
    Apply a % revenue decline shock to a value (e.g. EBITDA).
    Formula: value × (1 - shock_percent / 100)

    Parameters
    ----------
    value         : Original value to shock (e.g. EBITDA, revenue)
    shock_percent : % decline to simulate (0–100)
    precision     : Decimal places

    Examples
    --------
    >>> apply_revenue_shock(1_80_00_000, 20)
    14400000.0
    >>> apply_revenue_shock(1_80_00_000, 100)
    0.0
    """
    if value is None:
        return None
    shock_percent = max(0.0, min(100.0, float(shock_percent)))
    return round(float(value) * (1 - shock_percent / 100), precision)


def loan_to_ebitda(
    loan_amount: Optional[Number],
    ebitda: Optional[Number],
    precision: int = 2,
) -> Optional[float]:
    """
    Loan-to-EBITDA = loan_amount / ebitda
    Indicates how many years of EBITDA required to repay the loan.
    Below 2.0 is considered healthy for most sectors.
    """
    return calculate_ratio(loan_amount, ebitda, precision=precision)


def estimated_annual_debt_obligation(
    interest_expense: Optional[Number],
    total_debt: Optional[Number],
    repayment_years: int = 5,
) -> float:
    """
    Estimated total annual debt obligation.
    Formula: interest_expense + (total_debt / repayment_years)

    Parameters
    ----------
    interest_expense : Annual interest / finance charges (INR)
    total_debt       : Total outstanding debt (INR)
    repayment_years  : Assumed repayment tenure in years (default 5)

    Returns 0.0 if both inputs are None.
    """
    interest = float(interest_expense) if interest_expense is not None else 0.0
    principal = (float(total_debt) / repayment_years) if total_debt is not None else 0.0
    return round(interest + principal, 2)


# ══════════════════════════════════════════════════════════════════════════════
#  NORMALISATION & UNIT CONVERSION
# ══════════════════════════════════════════════════════════════════════════════

def to_lakhs(amount: Optional[Number], precision: int = 2) -> Optional[float]:
    """Convert absolute INR to Lakhs (÷ 1,00,000)."""
    if amount is None:
        return None
    return round(float(amount) / 1_00_000, precision)


def to_crores(amount: Optional[Number], precision: int = 2) -> Optional[float]:
    """Convert absolute INR to Crores (÷ 1,00,00,000)."""
    if amount is None:
        return None
    return round(float(amount) / 1_00_00_000, precision)


def from_lakhs(amount: Optional[Number]) -> Optional[float]:
    """Convert Lakhs to absolute INR (× 1,00,000)."""
    if amount is None:
        return None
    return float(amount) * 1_00_000


def from_crores(amount: Optional[Number]) -> Optional[float]:
    """Convert Crores to absolute INR (× 1,00,00,000)."""
    if amount is None:
        return None
    return float(amount) * 1_00_00_000


def normalise_to_absolute(
    amount: Optional[Number],
    unit: str = "absolute",
) -> Optional[float]:
    """
    Normalise an amount to absolute INR based on unit string.

    Parameters
    ----------
    amount : Raw numeric value
    unit   : 'absolute' | 'lakhs' | 'crores'

    Examples
    --------
    >>> normalise_to_absolute(10, 'crores')
    100000000.0
    >>> normalise_to_absolute(250, 'lakhs')
    25000000.0
    """
    if amount is None:
        return None
    unit = unit.strip().lower()
    if unit in ("lakhs", "lakh", "lac"):
        return from_lakhs(amount)
    if unit in ("crores", "crore", "cr"):
        return from_crores(amount)
    return float(amount)


# ══════════════════════════════════════════════════════════════════════════════
#  SCORING UTILITIES
# ══════════════════════════════════════════════════════════════════════════════

def weighted_average(
    scores: list[Optional[Number]],
    weights: list[float],
    precision: int = 2,
) -> Optional[float]:
    """
    Weighted average of scores. Skips None scores (redistributes weight).

    Parameters
    ----------
    scores  : List of numeric scores (None = missing/unavailable)
    weights : List of corresponding weights (must match len of scores)
    precision : Decimal places

    Returns None if no valid scores exist.

    Examples
    --------
    >>> weighted_average([80, 70, 60], [0.4, 0.35, 0.25])
    72.5
    >>> weighted_average([80, None, 60], [0.4, 0.35, 0.25])
    73.85
    """
    if len(scores) != len(weights):
        raise ValueError("scores and weights must have the same length.")

    total_weight = 0.0
    weighted_sum = 0.0
    for score, weight in zip(scores, weights):
        if score is not None:
            weighted_sum += float(score) * weight
            total_weight += weight

    if total_weight == 0:
        return None
    return round(weighted_sum / total_weight, precision)


def clamp(
    value: Optional[Number],
    low: Number = 0,
    high: Number = 100,
) -> Optional[float]:
    """
    Clamp a value to [low, high]. Returns None if value is None.

    Examples
    --------
    >>> clamp(110)
    100
    >>> clamp(-5)
    0
    >>> clamp(75)
    75
    """
    if value is None:
        return None
    return float(max(low, min(high, value)))


def band_lookup(
    value: float,
    bands: list[tuple],
) -> tuple:
    """
    Generic band/threshold lookup for scoring tables.
    Supports both single-threshold and range-based band tables.

    Single-threshold format : [(threshold, *payload), ...]  — descending order
    Range-based format      : [(low, high, *payload), ...]

    Returns the payload tuple of the matching band, or the last band as fallback.

    Examples
    --------
    >>> band_lookup(18.5, [(20, 'A'), (15, 'B'), (10, 'C'), (0, 'D')])
    ('B',)
    >>> band_lookup(0.97, [(0.95, 1.05, 'Perfect'), (0.85, 1.15, 'Good')])
    ('Perfect',)
    """
    for entry in bands:
        if len(entry) < 2:
            continue
        if isinstance(entry[1], (int, float)):
            # Range format: (low, high, *payload)
            low, high, *payload = entry
            if low <= value < high:
                return tuple(payload)
        else:
            # Single threshold: (threshold, *payload)
            threshold, *payload = entry
            if value >= threshold:
                return tuple(payload)
    # Fallback: return payload of last band
    last = bands[-1]
    return tuple(last[1:]) if len(last) > 1 else ()