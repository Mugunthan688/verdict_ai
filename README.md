# ⚖️ VERDICT — AI Credit Forensics & Decision Engine

![Version](https://img.shields.io/badge/version-1.0.0-blue?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?style=flat-square&logo=fastapi&logoColor=white)
![Status](https://img.shields.io/badge/status-Hackathon%20Build-brightgreen?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-lightgrey?style=flat-square)

> **VERDICT** forensically cross-verifies GST returns, bank statements, and P&L data — investigates like a detective, stress-tests like a risk officer, and delivers a **Truth-Verified Credit Verdict in under 10 minutes.**

---

## 📌 The Problem

Traditional credit underwriting for Indian SMEs and MSMEs is:
- **Slow** — Takes 10–30 days for manual document review
- **Manipulable** — Standalone P&L documents are easy to falsify
- **Siloed** — GST, banking, and financial data are never cross-verified
- **Opaque** — No explainability for rejection decisions

## 💡 Our Solution

VERDICT uses a **4-pillar forensic engine** that simultaneously analyses:

| Pillar | What it does |
|--------|-------------|
| 🔺 **Golden Triangle** | Cross-verifies GST revenue vs Bank credits vs P&L sales |
| ⚡ **Pulse Detector** | Detects anomalies — divergences, zero expenses, suspicious patterns |
| 🔥 **Stress Test** | Simulates revenue shocks, rate hikes, and debt serviceability |
| 🕸️ **Network Graph** | Maps directors, related parties, and transaction relationships |

---

## 🎥 Demo

```
Upload Documents → Fill Company Details → Click Analyze → Get VERDICT
```

**Sample Verdict Output:**
```json
{
  "verdict": "STRONG",
  "composite_score": 82,
  "recommendation": {
    "decision": "APPROVE",
    "summary": "Borrower demonstrates strong financial health and adequate debt serviceability."
  }
}
```

---

## 🏗️ Project Structure

```
verdict-ai/
│
├── backend/                        # FastAPI backend
│   ├── main.py                     # App entry point, router mounts
│   ├── config.py                   # All project-wide settings & constants
│   │
│   ├── api/
│   │   ├── upload_api.py           # POST /upload/upload_document
│   │   ├── analysis_api.py         # POST /analysis/financial_analysis
│   │   └── verdict_api.py          # POST /verdict/verdict
│   │
│   ├── services/
│   │   ├── document_parser.py      # PDF text & financial data extraction
│   │   ├── golden_triangle.py      # GST × Bank × P&L cross-verification
│   │   ├── score_engine.py         # Weighted scoring (Profitability 40%, Liquidity 35%, Leverage 25%)
│   │   ├── pulse_detector.py       # Anomaly & divergence signal detection
│   │   ├── stress_test.py          # DSCR, ICR, revenue shock simulation
│   │   ├── network_graph.py        # Entity relationship graph builder
│   │   └── verdict_generator.py    # Final composite verdict engine
│   │
│   ├── models/
│   │   └── financial_model.py      # 22 Pydantic models (request + response)
│   │
│   ├── utils/
│   │   └── calculations.py         # 20+ pure financial math helpers
│   │
│   └── data/
│       ├── sector_benchmarks.json  # 13 sectors × 11 benchmark fields
│       └── sample_inputs.json      # Sample API payloads for testing
│
├── frontend/                       # Vanilla JS frontend
│   ├── index.html                  # Landing + document upload page
│   ├── dashboard.html              # Full analytics dashboard
│   ├── css/
│   │   └── style.css               # Dark fintech UI stylesheet
│   ├── js/
│   │   ├── upload.js               # File upload, form handling, API call
│   │   ├── dashboard.js            # Dashboard data rendering
│   │   ├── stress_slider.js        # Interactive stress simulation sliders
│   │   └── graph.js                # SVG force-directed network graph
│   └── assets/                     # Icons, images
│
├── requirements.txt                # Python dependencies
└── README.md                       # This file
```

---

## 🔧 Tech Stack

### Backend
| Technology | Purpose |
|------------|---------|
| **Python 3.10+** | Core language |
| **FastAPI** | REST API framework |
| **Pydantic v2** | Data validation & models |
| **PyMuPDF (fitz)** | PDF text extraction |
| **Uvicorn** | ASGI server |

### Frontend
| Technology | Purpose |
|------------|---------|
| **HTML5** | Page structure |
| **CSS3** | Dark fintech UI, animations |
| **Vanilla JavaScript** | All interactivity, no frameworks |
| **Fetch API** | Backend communication |
| **SVG** | Force-directed network graph |

### Fonts
- **Sora** — Headings & body
- **Space Mono** — Numbers, labels, mono data

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10 or higher
- pip

### 1. Clone the Repository
```bash
git clone https://github.com/your-username/verdict-ai.git
cd verdict-ai
```

### 2. Install Backend Dependencies
```bash
cd backend
pip install -r requirements.txt
```

### 3. Set Environment Variables (Optional)
```bash
# Create a .env file or export directly
export APP_ENV=development
export HOST=0.0.0.0
export PORT=8000
export ANTHROPIC_API_KEY=your_key_here   # optional, for AI features
```

### 4. Start the Backend Server
```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

The API will be live at: `http://localhost:8000`  
Swagger docs at: `http://localhost:8000/docs`

### 5. Open the Frontend
```bash
# Simply open in browser — no build step needed
open frontend/index.html

# Or serve with a simple HTTP server
cd frontend
python -m http.server 5500
# Then visit: http://localhost:5500
```

---

## 📡 API Reference

### Base URL
```
http://localhost:8000
```

### Endpoints

#### `GET /health`
Health check — confirms the server is running.

```json
{ "status": "ok", "version": "1.0.0" }
```

---

#### `POST /upload/upload_document`
Upload a PDF (GST / Bank / P&L) for automated text extraction.

**Request:** `multipart/form-data`
| Field | Type | Description |
|-------|------|-------------|
| `file` | `file` | PDF file (max 20MB) |
| `document_type` | `string` | `gst` / `bank` / `pl` |

**Response:**
```json
{
  "status": "success",
  "document_type": "gst",
  "extracted": {
    "gst_revenue": 100000000,
    "bank_credits": 95000000
  }
}
```

---

#### `POST /analysis/financial_analysis`
Run the full 4-pillar forensic analysis.

**Request Body:**
```json
{
  "company_name": "Acme Manufacturing Pvt Ltd",
  "sector": "manufacturing",
  "gst_revenue": 100000000,
  "bank_credits": 95000000,
  "pl_sales": 98000000,
  "ebitda": 18000000,
  "total_debt": 40000000,
  "interest_expense": 4800000,
  "loan_amount": 15000000,
  "revenue_shock_percent": 20.0,
  "directors": ["Rajesh Kumar", "Priya Sharma"]
}
```

**Response:**
```json
{
  "status": "success",
  "golden_triangle": {
    "profitability_score": 85,
    "liquidity_score": 72,
    "leverage_score": 80,
    "overall_score": 79,
    "verdict": "STRONG — Low Credit Risk"
  },
  "pulse_signals": {
    "risk_level": "CLEAR",
    "signal_count": 0,
    "risk_signals": []
  },
  "stress_test": {
    "dscr": { "value": 3.75, "rating": "STRONG" },
    "overall_verdict": { "verdict": "PASS" }
  },
  "network_graph": {
    "nodes": [...],
    "edges": [...],
    "summary": { "network_risk_level": "CLEAR" }
  }
}
```

---

#### `POST /verdict/verdict`
Generate the final credit verdict from all analysis results.

**Request Body:**
```json
{
  "company": "Acme Manufacturing Pvt Ltd",
  "sector": "manufacturing",
  "golden_triangle": { ... },
  "pulse_signals": { ... },
  "stress_test": { ... },
  "network_graph": { ... },
  "cibil_score": 760,
  "loan_amount": 15000000,
  "loan_purpose": "Working Capital"
}
```

**Response:**
```json
{
  "verdict": "STRONG",
  "composite_score": 82,
  "recommendation": {
    "decision": "APPROVE",
    "summary": "Strong financials. Low risk."
  },
  "pillar_breakdown": {
    "golden_triangle": { "score": 79, "weight": 0.35 },
    "stress_test":     { "score": 100, "weight": 0.30 },
    "pulse_signals":   { "score": 100, "weight": 0.20 },
    "network_graph":   { "score": 100, "weight": 0.15 }
  },
  "hard_stop_triggered": false
}
```

---

## 🧠 How the Scoring Works

### Golden Triangle (Cross-Verification)
```
Profitability Score  × 40%
Liquidity Score      × 35%
Leverage Score       × 25%
─────────────────────────────
Golden Triangle Score (0–100)
```

### Final Composite Score
```
Golden Triangle  × 35%
Stress Test      × 30%
Pulse Signals    × 20%
Network Graph    × 15%
─────────────────────────────
Composite Score  +/- CIBIL Adjustment
```

### Verdict Thresholds
| Score | Verdict | Decision |
|-------|---------|----------|
| ≥ 70 | ✅ **STRONG** | APPROVE |
| 45–69 | ⚠️ **MODERATE** | APPROVE WITH CONDITIONS |
| < 45 | ❌ **WEAK** | REJECT |

### Hard Stops (Auto-WEAK regardless of score)
- Stress Test verdict = **REJECT**
- Pulse risk level = **CRITICAL**
- Network risk = **HIGH**
- CIBIL Score < **550**

---

## ⚡ Pulse Signal Types

| Signal | Trigger Condition | Severity |
|--------|------------------|----------|
| `BANK_GST_DIVERGENCE` | Bank credits vs GST gap > 30% | HIGH |
| `PL_GST_DIVERGENCE` | P&L sales vs GST gap > 20% | MEDIUM |
| `ELECTRICITY_COST_ANOMALY` | Electricity > 15% of revenue | MEDIUM |
| `MAINTENANCE_CAPEX_ANOMALY` | Maintenance > 10% of revenue | MEDIUM |
| `ENVIRONMENTAL_EXPENSE_HIGH` | Env expense > 5% of revenue | LOW |
| `ZERO_OPERATIONAL_EXPENSES` | All operational costs = 0 | HIGH |

---

## 🏦 Supported Sectors

`manufacturing` · `textile` · `steel` · `chemical` · `food_processing` · `trading` · `retail` · `services` · `it` · `construction` · `finance` · `agriculture` · `default`

Each sector has 11 benchmark fields with 4-tier ratings (weak / adequate / strong / excellent).

---

## 🧪 Testing with Sample Data

### Option 1 — Frontend Button
Click **"🧪 Load Sample Data"** on the upload page. It fills all fields automatically.

### Option 2 — Sample PDFs
Three pre-built sample PDFs are available for upload testing:

| File | Contains |
|------|---------|
| `gst_sample.pdf` | GSTR-9 annual return, GST Revenue: ₹10 Cr |
| `bank_statement_sample.pdf` | 12-month HDFC bank statement, Credits: ₹6 Cr |
| `pnl_sample.pdf` | FY 2023-24 P&L, Net Sales: ₹9.5 Cr, EBITDA: ₹1.8 Cr |

### Option 3 — Direct API (Postman / curl)
```bash
curl -X POST http://localhost:8000/analysis/financial_analysis \
  -H "Content-Type: application/json" \
  -d '{
    "company_name": "Acme Manufacturing Pvt Ltd",
    "sector": "manufacturing",
    "gst_revenue": 100000000,
    "bank_credits": 95000000,
    "pl_sales": 98000000,
    "ebitda": 18000000,
    "total_debt": 40000000,
    "interest_expense": 4800000
  }'
```

---

## 🌐 Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_ENV` | `development` | `development` / `production` / `testing` |
| `HOST` | `0.0.0.0` | Server bind host |
| `PORT` | `8000` | Server port |
| `UPLOAD_FOLDER` | `backend/uploads/` | PDF upload directory |
| `MAX_UPLOAD_SIZE_MB` | `20` | Max PDF size in MB |
| `DEFAULT_REVENUE_SHOCK_PCT` | `20.0` | Default stress test shock % |
| `CIBIL_HARD_STOP_THRESHOLD` | `550` | Min CIBIL before hard stop |
| `VERDICT_STRONG_THRESHOLD` | `70` | Score threshold for STRONG |
| `VERDICT_MODERATE_THRESHOLD` | `45` | Score threshold for MODERATE |
| `LOG_LEVEL` | `DEBUG` (dev) / `INFO` (prod) | Logging verbosity |
| `ANTHROPIC_API_KEY` | — | Optional — for AI-assisted analysis |

---

## 📦 Requirements

```
fastapi>=0.100.0
uvicorn[standard]>=0.23.0
pydantic>=2.0.0
python-multipart>=0.0.6
PyMuPDF>=1.23.0
python-dotenv>=1.0.0
```

---

## 🗺️ Roadmap

- [ ] OCR support for scanned PDFs
- [ ] GSTIN API integration for live GST verification
- [ ] Bureau API integration (CIBIL / Experian)
- [ ] MCA21 director history lookup
- [ ] CAM report PDF export
- [ ] Multi-year trend analysis
- [ ] WhatsApp / SMS verdict delivery for rural MSMEs

---

## 👥 Team

Built with ❤️ for the hackathon.

| Role | Responsibility |
|------|---------------|
| Backend Engineer | FastAPI, scoring engine, PDF parsing |
| Frontend Engineer | Dashboard UI, graph visualisation |
| Data & Finance | Sector benchmarks, scoring logic |

---

## 📄 License

This project is licensed under the MIT License.

---

<div align="center">

**VERDICT** — *Because Credit Decisions Deserve the Truth.*

⚖️

</div>