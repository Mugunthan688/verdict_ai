from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.upload_api import upload_router
from api.analysis_api import analysis_router
from api.verdict_api import verdict_router

app = FastAPI(
    title="VERDICT — AI Credit Forensics & Decision Engine",
    description=(
        "VERDICT forensically verifies multi-source financial data, "
        "investigates like a detective, stress-tests like a risk officer, "
        "and delivers a Truth-Verified Credit Verdict in 10 minutes."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload_router, prefix="/upload", tags=["Document Upload"])
app.include_router(analysis_router, prefix="/analysis", tags=["Credit Analysis"])
app.include_router(verdict_router, prefix="/verdict", tags=["Verdict Engine"])


@app.get("/", tags=["Health"])
async def root():
    return {
        "service": "VERDICT AI Backend",
        "status": "operational",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "healthy"}