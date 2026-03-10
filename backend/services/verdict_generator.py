"""
services/verdict_generator.py
──────────────────────────────
Verdict Generator — Final AI Credit Decision Engine

Aggregates outputs from all analysis modules (Golden Triangle, Pulse Detector,
Stress Test, Network Graph) and delivers a final, explainable credit verdict.

Called by:  api/verdict_api.py  →  generate_verdict(...)
"""

from __future__ import annotations
import logging
from typing import Optional

logger = logging.getLogger(__name__)


# ── Verdict Labels ────────────────────────────────────────────────────────────
VERDICT_STRONG    = "STRONG"
VERDICT_MODERATE  = "MODERATE"
VERDICT_WEAK      = "WEAK"

# ── Score Weights (must sum to 1.0) ───────────────────────────────────────────
WEIGHTS = {
    "golden_triangle": 0.35,   # financial health fundamentals
    "stress_test":     0.30,   # debt serviceability under pressure
    "pulse_signals":   0.20,   # operational risk signals
    "network_graph":   0.15,   # entity & relationship risk
}

# ── Verdict Thresholds ────────────────────────────────────────────────────────
THRESHOLD_STRONG    = 70     # composite ≥ 70 → STRONG
THRESHOLD_MODERATE  = 45     # composite ≥ 45 → MODERATE
                             # composite  < 45 → WEAK

# ── CIBIL Score contribution (bonus/penalty on composite) ─────────────────────
CIBIL_BANDS = [
    (750, +8,  "Excellent CIBIL score — positive credit signal."),
    (700, +4,  "Good CIBIL score — acceptable credit history."),
    (650,  0,  "Average CIBIL score — neutral."),
    (600, -5,  "Below-average CIBIL score — exercise caution."),
    (  0, -12, "Poor CIBIL score — high default risk indicator."),
]

# ── Pulse risk-level → score mapping ─────────────────────────────────────────
PULSE_RISK_SCORES = {
    "CLEAR":    100,
    "LOW":       80,
    "MEDIUM":    55,
    "HIGH":      30,
    "CRITICAL":  10,
}

# ── Stress overall_verdict → score mapping ────────────────────────────────────
STRESS_VERDICT_SCORES = {
    "PASS":        100,
    "CONDITIONAL":  65,
    "WATCH":        40,
    "REJECT":       10,
    "UNAVAILABLE":  50,   # neutral if data missing
}

# ── Network risk-level → score mapping ───────────────────────────────────────
NETWORK_RISK_SCORES = {
    "CLEAR":   100,
    "MEDIUM":   60,
    "HIGH":     25,
}

# ── Hard-stop conditions (auto WEAK regardless of score) ─────────────────────
HARD_STOP_STRESS_VERDICTS   = {"REJECT"}
HARD_STOP_PULSE_LEVELS      = {"CRITICAL"}
HARD_STOP_NETWORK_LEVELS    = {"HIGH"}
HARD_STOP_CIBIL_BELOW       = 550


# ── Helpers ───────────────────────────────────────────────────────────────────

def _safe_get(d: dict, *keys, default=None):
    """Safely traverse nested dict keys."""
    for key in keys:
        if not isinstance(d, dict):
            return default
        d = d.get(key, default)
        if d is None:
            return default
    return d


def _cibil_adjustment(cibil_score: Optional[int]) -> tuple[int, str]:
    if cibil_score is None:
        return 0, "CIBIL score not provided — no adjustment applied."
    for threshold, adjustment, reason in CIBIL_BANDS:
        if cibil_score >= threshold:
            return adjustment, reason
    return -12, "Poor CIBIL score — high default risk indicator."


def _check_hard_stops(
    stress_verdict: str,
    pulse_risk_level: str,
    network_risk_level: str,
    cibil_score: Optional[int],
) -> tuple[bool, list[str]]:
    """Returns (is_hard_stop, reasons)."""
    reasons = []
    if stress_verdict in HARD_STOP_STRESS_VERDICTS:
        reasons.append(f"Stress test verdict is '{stress_verdict}' — critical debt serviceability failure.")
    if pulse_risk_level in HARD_STOP_PULSE_LEVELS:
        reasons.append(f"Pulse risk level is '{pulse_risk_level}' — severe operational anomalies detected.")
    if network_risk_level in HARD_STOP_NETWORK_LEVELS:
        reasons.append(f"Network risk level is '{network_risk_level}' — high entity relationship risk.")
    if cibil_score is not None and cibil_score < HARD_STOP_CIBIL_BELOW:
        reasons.append(f"CIBIL score {cibil_score} is critically low (below {HARD_STOP_CIBIL_BELOW}).")
    return len(reasons) > 0, reasons


# ── Pillar scorers ────────────────────────────────────────────────────────────

def _score_golden_triangle(golden_triangle: dict) -> tuple[float, dict]:
    overall = _safe_get(golden_triangle, "overall_score", default=None)
    if overall is None:
        return 50.0, {"note": "Golden Triangle overall_score missing — defaulting to 50."}
    score = max(0.0, min(100.0, float(overall)))
    return score, {
        "overall_score":       overall,
        "profitability_score": golden_triangle.get("profitability_score"),
        "liquidity_score":     golden_triangle.get("liquidity_score"),
        "leverage_score":      golden_triangle.get("leverage_score"),
        "gt_verdict":          golden_triangle.get("verdict"),
    }


def _score_stress_test(stress_test: dict) -> tuple[float, dict]:
    verdict_str = _safe_get(stress_test, "overall_verdict", "verdict", default="UNAVAILABLE")
    score       = float(STRESS_VERDICT_SCORES.get(verdict_str, 50))
    dscr        = _safe_get(stress_test, "dscr", "value")
    icr         = _safe_get(stress_test, "interest_coverage", "value")
    shock       = _safe_get(stress_test, "revenue_shock", "survival")
    return score, {
        "stress_verdict":            verdict_str,
        "dscr":                      dscr,
        "interest_coverage_ratio":   icr,
        "revenue_shock_survival":    shock,
    }


def _score_pulse(pulse_signals: dict) -> tuple[float, dict]:
    risk_level   = pulse_signals.get("risk_level", "MEDIUM")
    signal_count = pulse_signals.get("signal_count", 0)
    score        = float(PULSE_RISK_SCORES.get(risk_level, 55))
    signals      = [s.get("signal") for s in pulse_signals.get("risk_signals", [])]
    return score, {
        "risk_level":    risk_level,
        "signal_count":  signal_count,
        "signals_fired": signals,
    }


def _score_network(network_graph: dict) -> tuple[float, dict]:
    risk_level  = _safe_get(network_graph, "summary", "network_risk_level", default="MEDIUM")
    flag_count  = _safe_get(network_graph, "summary", "risk_flag_count",    default=0)
    risk_flags  = _safe_get(network_graph, "summary", "risk_flags",         default=[])
    score       = float(NETWORK_RISK_SCORES.get(risk_level, 60))
    return score, {
        "network_risk_level": risk_level,
        "risk_flag_count":    flag_count,
        "risk_flags":         risk_flags,
    }


# ── Recommendation builder ────────────────────────────────────────────────────

def _build_recommendation(
    verdict: str,
    composite_score: float,
    loan_amount: Optional[float],
    loan_purpose: Optional[str],
    hard_stop_reasons: list[str],
    pillar_details: dict,
) -> dict:
    """Build a structured recommendation block for the credit officer."""

    base: dict = {
        "verdict":         verdict,
        "composite_score": round(composite_score, 2),
        "loan_amount":     loan_amount,
        "loan_purpose":    loan_purpose,
    }

    if verdict == VERDICT_STRONG:
        base["decision"]       = "APPROVE"
        base["conditions"]     = ["Standard KYC and documentation required."]
        base["monitoring"]     = "Quarterly financial review."
        base["summary"]        = (
            "The borrower demonstrates strong financial health, low operational risk, "
            "and adequate debt serviceability. Loan approval is recommended."
        )

    elif verdict == VERDICT_MODERATE:
        base["decision"]   = "APPROVE WITH CONDITIONS"
        conditions         = [
            "Enhanced due diligence required.",
            "Collateral or personal guarantee recommended.",
            "Covenant: maintain DSCR above 1.25x throughout loan tenure.",
        ]
        # Add specific conditions based on weakest pillars
        weak_pillars = [k for k, v in pillar_details.items()
                        if isinstance(v, dict) and v.get("score", 100) < 55]
        if weak_pillars:
            conditions.append(
                f"Monitor closely: {', '.join(weak_pillars)} showed elevated risk."
            )
        base["conditions"]  = conditions
        base["monitoring"]  = "Monthly bank statement review for first 6 months, then quarterly."
        base["summary"]     = (
            "The borrower has acceptable but moderate financial indicators. "
            "Approval is possible with additional safeguards and active monitoring."
        )

    else:  # WEAK
        base["decision"]   = "REJECT"
        base["conditions"] = []
        base["monitoring"] = "N/A"
        base["summary"]    = (
            "The borrower presents significant credit risk across one or more critical dimensions. "
            "Lending is not advised without substantial collateral or co-borrower support."
        )
        if hard_stop_reasons:
            base["hard_stop_reasons"] = hard_stop_reasons

    return base


# ── Public API ────────────────────────────────────────────────────────────────

def generate_verdict(
    company: str,
    sector: str,
    golden_triangle: dict,
    pulse_signals: dict,
    stress_test: dict,
    network_graph: dict,
    cibil_score: Optional[int] = None,
    loan_amount: Optional[float] = None,
    loan_purpose: Optional[str] = None,
) -> dict:
    """
    Entry point called by verdict_api.py.

    Parameters
    ----------
    company         : Borrower company name
    sector          : Business sector
    golden_triangle : Output from services.golden_triangle.calculate_golden_triangle()
    pulse_signals   : Output from services.pulse_detector.detect_pulse()
    stress_test     : Output from services.stress_test.run_stress_test()
    network_graph   : Output from services.network_graph.generate_network()
    cibil_score     : CIBIL / credit bureau score (optional)
    loan_amount     : Loan amount requested in INR (optional)
    loan_purpose    : Purpose of the loan (optional)

    Returns
    -------
    dict with keys:
        verdict             : "STRONG" | "MODERATE" | "WEAK"
        composite_score     : float (0–100)
        recommendation      : dict
        pillar_breakdown    : dict
        hard_stop_triggered : bool
        cibil_adjustment    : dict
    """
    logger.info("Verdict Generator — company=%s sector=%s cibil=%s", company, sector, cibil_score)

    # ── Score each pillar ─────────────────────────────────────────────────────
    gt_score,  gt_detail  = _score_golden_triangle(golden_triangle)
    st_score,  st_detail  = _score_stress_test(stress_test)
    pls_score, pls_detail = _score_pulse(pulse_signals)
    net_score, net_detail = _score_network(network_graph)

    # ── Weighted composite ────────────────────────────────────────────────────
    composite = (
        gt_score  * WEIGHTS["golden_triangle"]
        + st_score  * WEIGHTS["stress_test"]
        + pls_score * WEIGHTS["pulse_signals"]
        + net_score * WEIGHTS["network_graph"]
    )

    # ── CIBIL adjustment ──────────────────────────────────────────────────────
    cibil_adj, cibil_reason = _cibil_adjustment(cibil_score)
    composite = max(0.0, min(100.0, composite + cibil_adj))

    # ── Hard-stop check ───────────────────────────────────────────────────────
    hard_stop, hard_stop_reasons = _check_hard_stops(
        stress_verdict    = st_detail.get("stress_verdict", ""),
        pulse_risk_level  = pls_detail.get("risk_level", ""),
        network_risk_level= net_detail.get("network_risk_level", ""),
        cibil_score       = cibil_score,
    )

    # ── Final verdict ─────────────────────────────────────────────────────────
    if hard_stop:
        verdict = VERDICT_WEAK
    elif composite >= THRESHOLD_STRONG:
        verdict = VERDICT_STRONG
    elif composite >= THRESHOLD_MODERATE:
        verdict = VERDICT_MODERATE
    else:
        verdict = VERDICT_WEAK

    # ── Pillar breakdown (for transparency) ───────────────────────────────────
    pillar_breakdown = {
        "golden_triangle": {**gt_detail,  "score": round(gt_score),  "weight": WEIGHTS["golden_triangle"]},
        "stress_test":     {**st_detail,  "score": round(st_score),  "weight": WEIGHTS["stress_test"]},
        "pulse_signals":   {**pls_detail, "score": round(pls_score), "weight": WEIGHTS["pulse_signals"]},
        "network_graph":   {**net_detail, "score": round(net_score), "weight": WEIGHTS["network_graph"]},
    }

    # ── Recommendation ────────────────────────────────────────────────────────
    recommendation = _build_recommendation(
        verdict           = verdict,
        composite_score   = composite,
        loan_amount       = loan_amount,
        loan_purpose      = loan_purpose,
        hard_stop_reasons = hard_stop_reasons,
        pillar_details    = pillar_breakdown,
    )

    logger.info(
        "Verdict Generator — composite=%.1f verdict=%s hard_stop=%s",
        composite, verdict, hard_stop,
    )

    return {
        "verdict":              verdict,
        "composite_score":      round(composite, 2),
        "recommendation":       recommendation,
        "pillar_breakdown":     pillar_breakdown,
        "hard_stop_triggered":  hard_stop,
        "hard_stop_reasons":    hard_stop_reasons,
        "cibil_adjustment":     {"points": cibil_adj, "reason": cibil_reason},
        "company":              company,
        "sector":               sector,
    }