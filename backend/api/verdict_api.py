from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from services.verdict_generator import generate_verdict

verdict_router = APIRouter()


class AnalysisResults(BaseModel):
    company: str
    sector: str
    golden_triangle: dict
    pulse_signals: dict
    stress_test: dict
    network_graph: dict
    cibil_score: Optional[int] = None
    loan_amount: Optional[float] = None
    loan_purpose: Optional[str] = None


@verdict_router.post("/verdict")
async def verdict(payload: AnalysisResults):
    try:
        verdict_result = generate_verdict(
            company=payload.company,
            sector=payload.sector,
            golden_triangle=payload.golden_triangle,
            pulse_signals=payload.pulse_signals,
            stress_test=payload.stress_test,
            network_graph=payload.network_graph,
            cibil_score=payload.cibil_score,
            loan_amount=payload.loan_amount,
            loan_purpose=payload.loan_purpose,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Verdict generation failed: {str(e)}")

    return {
        "status": "success",
        "company": payload.company,
        "verdict": verdict_result,
    }