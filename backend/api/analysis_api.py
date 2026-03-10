from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from models.financial_model import FinancialData


from services.golden_triangle import calculate_golden_triangle
from services.pulse_detector import detect_pulse
from services.stress_test import run_stress_test
from services.network_graph import generate_network
from services.score_engine import calculate_overall_score
from services.verdict_generator import generate_verdict

analysis_router = APIRouter()


class FinancialInput(BaseModel):
    company_name: str
    gst_revenue: float
    bank_credits: float
    pl_sales: float
    sector: str
    electricity_cost: Optional[float] = None
    maintenance_capex: Optional[float] = None
    environmental_expense: Optional[float] = None
    ebitda: Optional[float] = None
    total_debt: Optional[float] = None
    interest_expense: Optional[float] = None
    net_cash_flow: Optional[float] = None
    loan_amount: Optional[float] = None
    revenue_shock_percent: Optional[float] = 20.0
    directors: Optional[list[str]] = []
    registered_address: Optional[str] = None
    related_parties: Optional[list[str]] = []
    bank_transactions: Optional[list[dict]] = []


@analysis_router.post("/financial_analysis")
async def financial_analysis(payload: FinancialInput):
    try:
        golden_triangle_results = calculate_golden_triangle(
            gst_revenue=payload.gst_revenue,
            bank_credits=payload.bank_credits,
            pl_sales=payload.pl_sales,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Golden Triangle error: {str(e)}")

    try:
        pulse_signals = detect_pulse(
            sector=payload.sector,
            electricity_cost=payload.electricity_cost,
            maintenance_capex=payload.maintenance_capex,
            environmental_expense=payload.environmental_expense,
            gst_revenue=payload.gst_revenue,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pulse Detector error: {str(e)}")

    try:
        stress_test_results = run_stress_test(
            ebitda=payload.ebitda,
            total_debt=payload.total_debt,
            interest_expense=payload.interest_expense,
            net_cash_flow=payload.net_cash_flow,
            loan_amount=payload.loan_amount,
            revenue_shock_percent=payload.revenue_shock_percent,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Stress Test error: {str(e)}")

    try:
        network_graph_results = generate_network(
            company_name=payload.company_name,
            directors=payload.directors,
            registered_address=payload.registered_address,
            related_parties=payload.related_parties,
            bank_transactions=payload.bank_transactions,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Network Graph error: {str(e)}")

    return {
        "status": "success",
        "company": payload.company_name,
        "sector": payload.sector,
        "golden_triangle": golden_triangle_results,
        "pulse_signals": pulse_signals,
        "stress_test": stress_test_results,
        "network_graph": network_graph_results,
    }
@analysis_router.post("/full_credit_pipeline")
def full_credit_pipeline(data: FinancialData):

    golden_result = calculate_golden_triangle(
        gst_revenue=data.gst_revenue,
        bank_credits=data.bank_credits,
        pl_sales=data.pl_sales
    )

    pulse_result = detect_pulse(
        sector=data.sector,
        electricity_cost=data.electricity_cost,
        maintenance_capex=data.maintenance_capex,
        environmental_expense=data.environmental_expense,
        gst_revenue=data.gst_revenue
    )

    stress_result = run_stress_test(
        ebitda=data.ebitda,
        total_debt=data.total_debt,
        interest_expense=data.interest_expense,
        net_cash_flow=data.net_cash_flow,
        loan_amount=data.loan_amount,
        revenue_shock_percent=data.revenue_shock_percent
    )

    network_result = generate_network(
        company_name=data.company_name,
        directors=data.directors,
        registered_address=data.registered_address,
        related_parties=data.related_parties,
        bank_transactions=data.bank_transactions
    )

    score = calculate_overall_score(
        golden_result,
        pulse_result,
        stress_result,
        network_result
    )

    verdict = generate_verdict(score)

    return {
        "golden_triangle": golden_result,
        "financial_pulse": pulse_result,
        "stress_test": stress_result,
        "network_graph": network_result,
        "credit_score": score,
        "verdict": verdict
    }
@analysis_router.get("/test")
def test():
    return {"message": "analysis router working"}


