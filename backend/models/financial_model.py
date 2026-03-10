"""
models/financial_model.py
──────────────────────────
Pydantic models for all VERDICT AI financial analysis endpoints.

Import map:
    upload_api.py    → UploadResponse, ParsedDocumentData, FinancialExtract
    analysis_api.py  → FinancialInput, AnalysisResponse
    verdict_api.py   → AnalysisResults, VerdictResponse
"""

from __future__ import annotations
from typing import Optional, Any
from pydantic import BaseModel, Field, field_validator, model_validator


# ══════════════════════════════════════════════════════════════════════════════
#  SHARED / PRIMITIVE MODELS
# ══════════════════════════════════════════════════════════════════════════════

class BankTransaction(BaseModel):
    """Single bank transaction entry from a bank statement."""

    counterparty: Optional[str] = Field(
        default=None,
        description="Name of the counterparty / beneficiary.",
        examples=["HDFC Bank", "Acme Traders"],
    )
    description: Optional[str] = Field(
        default=None,
        description="Narration or description from the bank statement.",
    )
    amount: float = Field(
        description="Transaction amount in INR (absolute value).",
        ge=0,
        examples=[500000.0],
    )
    type: str = Field(
        description="Transaction direction: 'CREDIT' or 'DEBIT'.",
        examples=["CREDIT", "DEBIT"],
    )
    date: Optional[str] = Field(
        default=None,
        description="Transaction date in YYYY-MM-DD format.",
        examples=["2024-03-15"],
    )

    @field_validator("type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        v = v.strip().upper()
        if v not in {"CREDIT", "DEBIT"}:
            raise ValueError("type must be 'CREDIT' or 'DEBIT'.")
        return v

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, v: float) -> float:
        if v < 0:
            raise ValueError("amount must be non-negative (use 'type' to indicate direction).")
        return v


# ══════════════════════════════════════════════════════════════════════════════
#  UPLOAD ENDPOINT MODELS
# ══════════════════════════════════════════════════════════════════════════════

class FinancialExtract(BaseModel):
    """
    Raw financial figures extracted from an uploaded document.
    Mirrors the output of services/document_parser.py → _extract_financials().
    """

    gst_revenue:       float  = Field(description="GST-declared turnover (INR).",       ge=0)
    bank_credits:      float  = Field(description="Total bank credits (INR).",           ge=0)
    pl_sales:          float  = Field(description="Net sales from P&L (INR).",           ge=0)
    ebitda:            float  = Field(description="EBITDA from P&L (INR).",              ge=0)
    total_debt:        float  = Field(description="Total outstanding borrowings (INR).", ge=0)
    interest_expense:  float  = Field(description="Annual interest/finance charges (INR).", ge=0)
    currency:          str    = Field(default="INR",  description="Currency code.")
    unit:              str    = Field(default="absolute", description="Unit: 'absolute' | 'lakhs' | 'crores'.")


class ParsedDocumentData(BaseModel):
    """
    Full output of services/document_parser.py → parse_document().
    Returned by POST /upload/upload_document.
    """

    filename:          str             = Field(description="Original filename of the uploaded document.")
    file_size_kb:      float           = Field(description="File size in kilobytes.", ge=0)
    total_pages:       int             = Field(description="Number of pages detected.", ge=0)
    document_type:     str             = Field(
        description="Detected document type: 'gst_return' | 'annual_report' | 'bank_statement' | 'general'.",
    )
    company_name:      str             = Field(description="Company name extracted from the document.")
    financial_year:    str             = Field(description="Financial year string, e.g. '2023-24'.")
    financials:        FinancialExtract = Field(description="Key financial figures extracted from the document.")
    raw_text_preview:  str             = Field(default="", description="First 500 characters of extracted text.")
    parse_status:      str             = Field(default="success", description="'success' or 'failed'.")


class UploadResponse(BaseModel):
    """Response envelope for POST /upload/upload_document."""

    status:   str               = Field(default="success")
    filename: str               = Field(description="Name of the uploaded file.")
    data:     ParsedDocumentData = Field(description="Parsed document data.")


# ══════════════════════════════════════════════════════════════════════════════
#  ANALYSIS ENDPOINT MODELS
# ══════════════════════════════════════════════════════════════════════════════

class FinancialData(BaseModel):
    """
    Core financial data model representing a company's financial position.
    Central model for revenue, profitability, assets, liabilities, and cash flow.
    """

    # ── Identity ──────────────────────────────────────────────────────────────
    company_name:   str  = Field(description="Legal name of the borrowing entity.")
    financial_year: str  = Field(default="2023-24", description="Financial year, e.g. '2023-24'.")
    currency:       str  = Field(default="INR",     description="Currency code.")

    # ── Revenue ───────────────────────────────────────────────────────────────
    revenue:        float = Field(description="Total gross revenue / turnover (INR).", ge=0)
    net_sales:      Optional[float] = Field(default=None, description="Net sales after returns/discounts (INR).", ge=0)
    gst_revenue:    Optional[float] = Field(default=None, description="GST-declared turnover (INR).", ge=0)
    bank_credits:   Optional[float] = Field(default=None, description="Total bank credits from statement (INR).", ge=0)
    other_income:   Optional[float] = Field(default=None, description="Non-operating / other income (INR).", ge=0)

    # ── Profitability ─────────────────────────────────────────────────────────
    gross_profit:       Optional[float] = Field(default=None, description="Gross profit (INR).", ge=0)
    ebitda:             Optional[float] = Field(default=None, description="EBITDA (INR).", ge=0)
    profit_before_tax:  Optional[float] = Field(default=None, description="Profit before tax (INR).")
    profit_after_tax:   Optional[float] = Field(default=None, description="Profit after tax / net profit (INR).")
    depreciation:       Optional[float] = Field(default=None, description="Depreciation & amortisation (INR).", ge=0)

    # ── Assets ────────────────────────────────────────────────────────────────
    total_assets:       Optional[float] = Field(default=None, description="Total assets (INR).", ge=0)
    current_assets:     Optional[float] = Field(default=None, description="Current assets (INR).", ge=0)
    fixed_assets:       Optional[float] = Field(default=None, description="Net fixed / tangible assets (INR).", ge=0)
    inventory:          Optional[float] = Field(default=None, description="Closing inventory/stock (INR).", ge=0)
    receivables:        Optional[float] = Field(default=None, description="Trade receivables / debtors (INR).", ge=0)
    cash_and_bank:      Optional[float] = Field(default=None, description="Cash and bank balances (INR).", ge=0)

    # ── Liabilities ───────────────────────────────────────────────────────────
    total_liabilities:  Optional[float] = Field(default=None, description="Total liabilities (INR).", ge=0)
    current_liabilities:Optional[float] = Field(default=None, description="Current liabilities (INR).", ge=0)
    total_debt:         Optional[float] = Field(default=None, description="Total outstanding borrowings (INR).", ge=0)
    long_term_debt:     Optional[float] = Field(default=None, description="Long-term debt component (INR).", ge=0)
    short_term_debt:    Optional[float] = Field(default=None, description="Short-term / working capital debt (INR).", ge=0)
    payables:           Optional[float] = Field(default=None, description="Trade payables / creditors (INR).", ge=0)

    # ── Cash Flow ─────────────────────────────────────────────────────────────
    net_cash_flow:          Optional[float] = Field(default=None, description="Net operating cash flow (INR).")
    interest_expense:       Optional[float] = Field(default=None, description="Interest / finance charges (INR).", ge=0)
    tax_paid:               Optional[float] = Field(default=None, description="Income tax paid (INR).", ge=0)
    capital_expenditure:    Optional[float] = Field(default=None, description="Capital expenditure (INR).", ge=0)

    # ── Equity ────────────────────────────────────────────────────────────────
    net_worth:          Optional[float] = Field(default=None, description="Shareholders' net worth / equity (INR).")
    paid_up_capital:    Optional[float] = Field(default=None, description="Paid-up share capital (INR).", ge=0)
    reserves_surplus:   Optional[float] = Field(default=None, description="Reserves and surplus (INR).")

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, v: str) -> str:
        return v.strip().upper()

    @model_validator(mode="after")
    def backfill_gst_revenue(self) -> "FinancialData":
        """If gst_revenue not provided, fall back to net_sales then revenue."""
        if self.gst_revenue is None:
            self.gst_revenue = self.net_sales if self.net_sales is not None else self.revenue
        return self


class FinancialInput(BaseModel):
    """
    Full input model for POST /analysis/financial_analysis.
    Mirrors analysis_api.py → FinancialInput exactly.
    """

    # ── Core identity ─────────────────────────────────────────────────────────
    company_name:   str   = Field(description="Legal name of the borrowing entity.")
    sector:         str   = Field(description="Business sector, e.g. 'manufacturing', 'trading'.")

    # ── Golden Triangle inputs ────────────────────────────────────────────────
    gst_revenue:    float = Field(description="GST-declared turnover (INR).",         ge=0)
    bank_credits:   float = Field(description="Total bank credits (INR).",            ge=0)
    pl_sales:       float = Field(description="Net sales from P&L (INR).",            ge=0)

    # ── Pulse Detector inputs ─────────────────────────────────────────────────
    electricity_cost:       Optional[float] = Field(default=None, description="Annual electricity expense (INR).", ge=0)
    maintenance_capex:      Optional[float] = Field(default=None, description="Annual maintenance capex (INR).",   ge=0)
    environmental_expense:  Optional[float] = Field(default=None, description="Environmental compliance expense (INR).", ge=0)

    # ── Stress Test inputs ────────────────────────────────────────────────────
    ebitda:                 Optional[float] = Field(default=None, description="EBITDA (INR).",                    ge=0)
    total_debt:             Optional[float] = Field(default=None, description="Total outstanding debt (INR).",    ge=0)
    interest_expense:       Optional[float] = Field(default=None, description="Interest/finance charges (INR).", ge=0)
    net_cash_flow:          Optional[float] = Field(default=None, description="Net operating cash flow (INR).")
    loan_amount:            Optional[float] = Field(default=None, description="Loan amount requested (INR).",    ge=0)
    revenue_shock_percent:  Optional[float] = Field(default=20.0, description="Revenue shock % for stress test (0–100).", ge=0, le=100)

    # ── Network Graph inputs ──────────────────────────────────────────────────
    directors:          Optional[list[str]]        = Field(default=[], description="List of director names.")
    registered_address: Optional[str]              = Field(default=None, description="Registered office address.")
    related_parties:    Optional[list[str]]        = Field(default=[], description="List of related entity names.")
    bank_transactions:  Optional[list[BankTransaction]] = Field(default=[], description="List of bank transactions.")

    @field_validator("sector")
    @classmethod
    def normalise_sector(cls, v: str) -> str:
        return v.strip().lower().replace(" ", "_").replace("-", "_")

    @field_validator("directors", "related_parties", mode="before")
    @classmethod
    def strip_empty_strings(cls, v: list) -> list:
        if v is None:
            return []
        return [x for x in v if x and str(x).strip()]

    @field_validator("revenue_shock_percent")
    @classmethod
    def validate_shock(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and not (0 <= v <= 100):
            raise ValueError("revenue_shock_percent must be between 0 and 100.")
        return v


# ══════════════════════════════════════════════════════════════════════════════
#  ANALYSIS RESPONSE MODELS
# ══════════════════════════════════════════════════════════════════════════════

class GoldenTriangleResult(BaseModel):
    """Output of services/golden_triangle.py → calculate_golden_triangle()."""

    profitability_score: int            = Field(description="Profitability pillar score (0–100).")
    liquidity_score:     int            = Field(description="Liquidity pillar score (0–100).")
    leverage_score:      int            = Field(description="Leverage pillar score (0–100).")
    overall_score:       int            = Field(description="Weighted overall score (0–100).")
    verdict:             str            = Field(description="Human-readable verdict label.")
    details:             dict[str, Any] = Field(default_factory=dict, description="Per-pillar metric details.")


class PulseSignalItem(BaseModel):
    """A single detected risk signal from the Pulse Detector."""

    signal:           str            = Field(description="Signal identifier, e.g. 'BANK_GST_DIVERGENCE'.")
    severity:         str            = Field(description="'HIGH' | 'MEDIUM' | 'LOW'.")
    message:          str            = Field(description="Human-readable explanation.")
    observed_ratio:   Optional[float]= Field(default=None, description="Observed metric ratio.")
    expected_min:     Optional[float]= Field(default=None)
    expected_max:     Optional[float]= Field(default=None)


class PulseResult(BaseModel):
    """Output of services/pulse_detector.py → detect_pulse()."""

    risk_signals: list[PulseSignalItem] = Field(default_factory=list)
    risk_level:   str                   = Field(description="'CLEAR' | 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL'.")
    signal_count: int                   = Field(description="Total number of risk signals fired.", ge=0)


class StressMetric(BaseModel):
    """A single stress test metric result."""

    value:       Optional[float] = Field(default=None, description="Computed ratio value.")
    rating:      str             = Field(description="Rating label: STRONG | ADEQUATE | MARGINAL | WEAK | CRITICAL | UNAVAILABLE.")
    description: str             = Field(description="Human-readable explanation of the rating.")


class RevenueShockResult(BaseModel):
    """Revenue shock simulation result."""

    shock_percent:               float            = Field(description="Simulated revenue decline %.")
    post_shock_ebitda:           Optional[float]  = Field(default=None)
    post_shock_coverage_ratio:   Optional[float]  = Field(default=None)
    survival_pct_of_obligation:  Optional[float]  = Field(default=None)
    survival:                    str              = Field(description="'RESILIENT' | 'STABLE' | 'VULNERABLE' | 'FRAGILE' | 'UNAVAILABLE'.")
    description:                 str              = Field(description="Survival label explanation.")


class StressTestResult(BaseModel):
    """Output of services/stress_test.py → run_stress_test()."""

    dscr:               StressMetric      = Field(description="Debt Service Coverage Ratio.")
    interest_coverage:  StressMetric      = Field(description="Interest Coverage Ratio.")
    leverage_ratio:     StressMetric      = Field(description="Loan-to-EBITDA leverage ratio.")
    cash_flow_adequacy: StressMetric      = Field(description="Cash flow vs total obligations.")
    revenue_shock:      RevenueShockResult= Field(description="Revenue shock simulation.")
    overall_verdict:    dict[str, Any]    = Field(description="Composite stress verdict.")


class NetworkNode(BaseModel):
    """A single node in the network graph."""

    id:         str            = Field(description="Unique node ID.")
    label:      str            = Field(description="Display label.")
    type:       str            = Field(description="NODE_TYPE: COMPANY | DIRECTOR | RELATED_PARTY | ADDRESS | TRANSACTION.")
    risk_flags: list[str]      = Field(default_factory=list)
    metadata:   dict[str, Any] = Field(default_factory=dict)


class NetworkEdge(BaseModel):
    """A single edge in the network graph."""

    source:   str            = Field(description="Source node ID.")
    target:   str            = Field(description="Target node ID.")
    type:     str            = Field(description="EDGE_TYPE: DIRECTS | RELATED_TO | REGISTERED_AT | TRANSACTS_WITH.")
    weight:   float          = Field(default=1.0, description="Edge weight / strength.")
    metadata: dict[str, Any] = Field(default_factory=dict)


class NetworkSummary(BaseModel):
    """Summary statistics and risk flags from the network graph."""

    total_nodes:          int            = Field(ge=0)
    total_edges:          int            = Field(ge=0)
    node_type_counts:     dict[str, int] = Field(default_factory=dict)
    edge_type_counts:     dict[str, int] = Field(default_factory=dict)
    risk_flags:           list[str]      = Field(default_factory=list)
    risk_flag_count:      int            = Field(ge=0)
    network_risk_level:   str            = Field(description="'CLEAR' | 'MEDIUM' | 'HIGH'.")


class NetworkGraphResult(BaseModel):
    """Output of services/network_graph.py → generate_network()."""

    nodes:   list[NetworkNode] = Field(default_factory=list)
    edges:   list[NetworkEdge] = Field(default_factory=list)
    summary: NetworkSummary


class AnalysisResponse(BaseModel):
    """Response envelope for POST /analysis/financial_analysis."""

    status:          str                = Field(default="success")
    company:         str
    sector:          str
    golden_triangle: GoldenTriangleResult
    pulse_signals:   PulseResult
    stress_test:     StressTestResult
    network_graph:   NetworkGraphResult


# ══════════════════════════════════════════════════════════════════════════════
#  VERDICT ENDPOINT MODELS
# ══════════════════════════════════════════════════════════════════════════════

class AnalysisResults(BaseModel):
    """
    Input model for POST /verdict/verdict.
    Mirrors verdict_api.py → AnalysisResults exactly.
    """

    company:      str                        = Field(description="Borrower company name.")
    sector:       str                        = Field(description="Business sector.")
    golden_triangle: dict[str, Any]          = Field(description="Output from calculate_golden_triangle().")
    pulse_signals:   dict[str, Any]          = Field(description="Output from detect_pulse().")
    stress_test:     dict[str, Any]          = Field(description="Output from run_stress_test().")
    network_graph:   dict[str, Any]          = Field(description="Output from generate_network().")
    cibil_score:     Optional[int]           = Field(default=None, description="CIBIL/credit bureau score.", ge=300, le=900)
    loan_amount:     Optional[float]         = Field(default=None, description="Loan amount requested (INR).", ge=0)
    loan_purpose:    Optional[str]           = Field(default=None, description="Purpose of the loan.")


class CibilAdjustment(BaseModel):
    points: int  = Field(description="Score points added or deducted based on CIBIL.")
    reason: str  = Field(description="Explanation for the adjustment.")


class VerdictRecommendation(BaseModel):
    """Structured credit recommendation from the verdict engine."""

    verdict:             str        = Field(description="'STRONG' | 'MODERATE' | 'WEAK'.")
    decision:            str        = Field(description="'APPROVE' | 'APPROVE WITH CONDITIONS' | 'REJECT'.")
    composite_score:     float      = Field(description="Final composite score (0–100).")
    summary:             str        = Field(description="Plain-language credit summary.")
    conditions:          list[str]  = Field(default_factory=list, description="Approval conditions, if any.")
    monitoring:          str        = Field(description="Recommended monitoring frequency.")
    loan_amount:         Optional[float] = Field(default=None)
    loan_purpose:        Optional[str]   = Field(default=None)
    hard_stop_reasons:   Optional[list[str]] = Field(default=None)


class VerdictOutput(BaseModel):
    """Core verdict output from services/verdict_generator.py → generate_verdict()."""

    verdict:             str                    = Field(description="Final verdict: 'STRONG' | 'MODERATE' | 'WEAK'.")
    composite_score:     float                  = Field(description="Final composite score (0–100).")
    recommendation:      VerdictRecommendation
    pillar_breakdown:    dict[str, Any]         = Field(description="Per-pillar score and detail breakdown.")
    hard_stop_triggered: bool                   = Field(description="True if any hard-stop condition was triggered.")
    hard_stop_reasons:   list[str]              = Field(default_factory=list)
    cibil_adjustment:    CibilAdjustment
    company:             str
    sector:              str


class VerdictResponse(BaseModel):
    """Response envelope for POST /verdict/verdict."""

    status:  str          = Field(default="success")
    company: str
    verdict: VerdictOutput