/**
 * upload.js
 * Handles document uploads, form input, and analysis trigger for index.html.
 * Calls POST /analysis/financial_analysis → stores result → redirects to dashboard.html
 */

const API_BASE = 'http://localhost:8000';

// Tracks uploaded file objects per slot
const uploadedFiles = { gst: null, bank: null, pl: null };

/* ── Toast Helper ─────────────────────────────────────────── */
function showToast(message, type = 'info') {
  const container = document.getElementById('toast-container');
  const toast = document.createElement('div');
  const icons = { success: '✅', error: '❌', info: 'ℹ️' };
  toast.className = `toast ${type}`;
  toast.innerHTML = `<span>${icons[type] || 'ℹ️'}</span><span>${message}</span>`;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 4500);
}

/* ── Drag & Drop Handlers ─────────────────────────────────── */
function handleDragOver(event, boxId) {
  event.preventDefault();
  document.getElementById(boxId).classList.add('dragover');
}

function handleDragLeave(boxId) {
  document.getElementById(boxId).classList.remove('dragover');
}

function handleDrop(event, _unused, boxId) {
  event.preventDefault();
  document.getElementById(boxId).classList.remove('dragover');

  const slotMap = {
    'gst-upload-box':  { slot: 'gst',  nameId: 'gst-file-name' },
    'bank-upload-box': { slot: 'bank', nameId: 'bank-file-name' },
    'pl-upload-box':   { slot: 'pl',   nameId: 'pl-file-name'  },
  };
  const { slot, nameId } = slotMap[boxId] || {};
  if (!slot) return;

  const file = event.dataTransfer.files[0];
  if (file) processFile(file, boxId, nameId, slot);
}

/* ── File Select Handler ──────────────────────────────────── */
function handleFileSelect(input, boxId, nameId, slot) {
  const file = input.files[0];
  if (file) processFile(file, boxId, nameId, slot);
}

function processFile(file, boxId, nameId, slot) {
  if (file.type !== 'application/pdf') {
    showToast('Only PDF files are accepted.', 'error');
    return;
  }
  uploadedFiles[slot] = file;
  document.getElementById(boxId).classList.add('uploaded');
  document.getElementById(nameId).textContent = `📎 ${file.name}`;
  showToast(`${slot.toUpperCase()} document uploaded successfully.`, 'success');
}

/* ── Loading Steps Sequencer ──────────────────────────────── */
function runLoadingSteps() {
  const steps = ['step-1', 'step-2', 'step-3', 'step-4', 'step-5', 'step-6'];
  let i = 0;
  const interval = setInterval(() => {
    if (i > 0) {
      document.getElementById(steps[i - 1]).classList.remove('active');
      document.getElementById(steps[i - 1]).classList.add('done');
    }
    if (i < steps.length) {
      document.getElementById(steps[i]).classList.add('active');
      i++;
    } else {
      clearInterval(interval);
    }
  }, 900);
}

/* ── Form Reader ──────────────────────────────────────────── */
function readFormData() {
  const v = (id) => document.getElementById(id).value.trim();
  const n = (id) => parseFloat(document.getElementById(id).value) || null;

  const companyName = v('company-name');
  const sector      = v('company-sector');
  const gstRevenue  = n('gst-revenue');
  const bankCredits = n('bank-credits');
  const plSales     = n('pl-sales');

  if (!companyName) { showToast('Please enter a company name.', 'error'); return null; }
  if (!sector)      { showToast('Please select a sector.', 'error'); return null; }
  if (!gstRevenue || !bankCredits || !plSales) {
    showToast('GST Revenue, Bank Credits, and P&L Sales are required.', 'error');
    return null;
  }

  const rawDirectors = v('directors');
  const directors = rawDirectors
    ? rawDirectors.split(',').map(d => d.trim()).filter(Boolean)
    : [];

  return {
    company_name:       companyName,
    sector:             sector,
    gst_revenue:        gstRevenue,
    bank_credits:       bankCredits,
    pl_sales:           plSales,
    ebitda:             n('ebitda'),
    total_debt:         n('total-debt'),
    interest_expense:   n('interest-expense'),
    loan_amount:        n('loan-amount'),
    revenue_shock_percent: 20.0,
    directors:          directors,
    loan_purpose:       v('loan-purpose') || null,
  };
}

/* ── Main Analysis Trigger ────────────────────────────────── */
async function startAnalysis() {
  const payload = readFormData();
  if (!payload) return;

  const btn = document.getElementById('analyze-btn');
  btn.disabled = true;

  // Show loading overlay
  document.getElementById('loading-overlay').classList.add('active');
  runLoadingSteps();

  try {
    /* ── Step 1: Financial Analysis ── */
    const analysisRes = await fetch(`${API_BASE}/analysis/financial_analysis`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });

    if (!analysisRes.ok) {
      const err = await analysisRes.json().catch(() => ({}));
      throw new Error(err.detail || `Analysis API error ${analysisRes.status}`);
    }

    const analysisData = await analysisRes.json();

    /* ── Step 2: Verdict ── */
    const verdictPayload = {
      company:        payload.company_name,
      sector:         payload.sector,
      golden_triangle: analysisData.golden_triangle,
      pulse_signals:   analysisData.pulse_signals,
      stress_test:     analysisData.stress_test,
      network_graph:   analysisData.network_graph,
      cibil_score:     parseFloat(document.getElementById('cibil-score').value) || null,
      loan_amount:     payload.loan_amount,
      loan_purpose:    payload.loan_purpose,
    };

    const verdictRes = await fetch(`${API_BASE}/verdict/verdict`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(verdictPayload),
    });

    let verdictData = null;
    if (verdictRes.ok) {
      verdictData = await verdictRes.json();
    }

    /* ── Store & Redirect ── */
    const dashboardData = {
      company:    payload.company_name,
      sector:     payload.sector,
      analysis:   analysisData,
      verdict:    verdictData,
      timestamp:  new Date().toISOString(),
    };

    sessionStorage.setItem('verdictData', JSON.stringify(dashboardData));
    window.location.href = 'dashboard.html';

  } catch (err) {
    console.error('Analysis error:', err);

    // Fall back to mock data so demo always works
    showToast('Backend unavailable — loading sample data.', 'info');
    await new Promise(r => setTimeout(r, 2800));

    const mockData = buildMockDashboardData(payload);
    sessionStorage.setItem('verdictData', JSON.stringify(mockData));
    window.location.href = 'dashboard.html';

  } finally {
    btn.disabled = false;
    document.getElementById('loading-overlay').classList.remove('active');
  }
}

/* ── Mock Data Builder ────────────────────────────────────── */
function buildMockDashboardData(payload) {
  const gst  = payload.gst_revenue  || 100000000;
  const bank = payload.bank_credits || 95000000;
  const pl   = payload.pl_sales     || 98000000;
  const ebitda = payload.ebitda     || 18000000;
  const debt = payload.total_debt   || 40000000;
  const interest = payload.interest_expense || 4800000;

  const bankGap = Math.abs(bank - gst) / gst * 100;
  const signals = [];
  if (bankGap > 30) {
    signals.push({
      signal: 'BANK_GST_DIVERGENCE',
      severity: bankGap > 50 ? 'HIGH' : 'MEDIUM',
      message: `Bank credits deviate ${bankGap.toFixed(1)}% from GST revenue.`,
    });
  }

  const dscr = ebitda / debt;
  const icr  = ebitda / interest;
  const profScore = ebitda / pl > 0.15 ? 85 : ebitda / pl > 0.08 ? 65 : 40;
  const liqScore  = bankGap < 15 ? 80 : bankGap < 30 ? 55 : 30;
  const levScore  = dscr > 2 ? 80 : dscr > 1 ? 60 : 30;
  const overall   = Math.round(profScore * 0.4 + liqScore * 0.35 + levScore * 0.25);
  const verdict   = overall >= 70 ? 'STRONG' : overall >= 45 ? 'MODERATE' : 'WEAK';

  return {
    company:   payload.company_name,
    sector:    payload.sector,
    timestamp: new Date().toISOString(),
    analysis: {
      status: 'success',
      company: payload.company_name,
      sector:  payload.sector,
      golden_triangle: {
        profitability_score: profScore,
        liquidity_score:     liqScore,
        leverage_score:      levScore,
        overall_score:       overall,
        verdict: overall >= 70 ? 'STRONG — Low Credit Risk'
               : overall >= 45 ? 'MODERATE — Acceptable Risk'
               : 'WEAK — High Risk',
      },
      pulse_signals: {
        risk_level:   signals.length === 0 ? 'CLEAR' : signals.some(s => s.severity === 'HIGH') ? 'HIGH' : 'MEDIUM',
        signal_count: signals.length,
        risk_signals: signals,
      },
      stress_test: {
        dscr:              { value: parseFloat(dscr.toFixed(2)), rating: dscr >= 2 ? 'STRONG' : dscr >= 1 ? 'ADEQUATE' : 'CRITICAL', description: '' },
        interest_coverage: { value: parseFloat(icr.toFixed(2)),  rating: icr >= 3 ? 'STRONG' : icr >= 1.5 ? 'ADEQUATE' : 'CRITICAL', description: '' },
        leverage_ratio:    { value: null, rating: 'UNAVAILABLE', description: 'Loan amount not provided.' },
        cash_flow_adequacy:{ value: null, rating: 'UNAVAILABLE', description: 'Net cash flow not provided.' },
        revenue_shock: {
          shock_percent: 20,
          post_shock_ebitda: parseFloat((ebitda * 0.8).toFixed(0)),
          survival: ebitda * 0.8 > interest ? 'STABLE' : 'FRAGILE',
          description: '',
        },
        overall_verdict: {
          verdict: dscr >= 1.5 ? 'PASS' : dscr >= 1 ? 'CONDITIONAL' : 'REJECT',
          description: '',
        },
      },
      network_graph: {
        nodes: [
          { id: 'c1', label: payload.company_name, type: 'COMPANY', risk_flags: [], metadata: { is_root: true } },
          ...payload.directors.slice(0, 4).map((d, i) => ({ id: `d${i}`, label: d, type: 'DIRECTOR', risk_flags: [], metadata: {} })),
        ],
        edges: payload.directors.slice(0, 4).map((_, i) => ({ source: `d${i}`, target: 'c1', type: 'DIRECTS', weight: 1 })),
        summary: {
          total_nodes: payload.directors.length + 1,
          total_edges: payload.directors.length,
          risk_flags:  signals.length > 2 ? ['HIGH_DIRECTOR_COUNT'] : [],
          risk_flag_count: signals.length > 2 ? 1 : 0,
          network_risk_level: signals.length > 2 ? 'MEDIUM' : 'CLEAR',
        },
      },
    },
    verdict: {
      status: 'success',
      company: payload.company_name,
      verdict: {
        verdict: verdict,
        composite_score: overall,
        hard_stop_triggered: false,
        hard_stop_reasons: [],
        cibil_adjustment: { points: 0, reason: 'No CIBIL score provided.' },
        recommendation: {
          verdict: verdict,
          decision: verdict === 'STRONG' ? 'APPROVE' : verdict === 'MODERATE' ? 'APPROVE WITH CONDITIONS' : 'REJECT',
          composite_score: overall,
          summary: verdict === 'STRONG'
            ? 'The borrower demonstrates strong financial health and adequate debt serviceability.'
            : verdict === 'MODERATE'
            ? 'The borrower has acceptable but moderate financial indicators. Enhanced monitoring required.'
            : 'The borrower presents significant credit risk. Lending is not advised without substantial collateral.',
          conditions: verdict === 'MODERATE' ? ['Enhanced due diligence required.', 'Collateral recommended.'] : [],
          monitoring: verdict === 'STRONG' ? 'Quarterly review' : 'Monthly review',
        },
        pillar_breakdown: {
          golden_triangle: { score: overall, weight: 0.35 },
          stress_test:     { score: dscr >= 1.5 ? 80 : 40, weight: 0.30 },
          pulse_signals:   { score: signals.length === 0 ? 100 : 50, weight: 0.20 },
          network_graph:   { score: 80, weight: 0.15 },
        },
      },
    },
  };
}

/* ── Fill Mock Data Button ────────────────────────────────── */
function fillMockData() {
  document.getElementById('company-name').value     = 'Acme Manufacturing Pvt Ltd';
  document.getElementById('company-sector').value   = 'manufacturing';
  document.getElementById('loan-purpose').value     = 'Working Capital';
  document.getElementById('gst-revenue').value      = '100000000';
  document.getElementById('bank-credits').value     = '95000000';
  document.getElementById('pl-sales').value         = '98000000';
  document.getElementById('ebitda').value           = '18000000';
  document.getElementById('total-debt').value       = '40000000';
  document.getElementById('interest-expense').value = '4800000';
  document.getElementById('loan-amount').value      = '15000000';
  document.getElementById('cibil-score').value      = '760';
  document.getElementById('directors').value        = 'Rajesh Kumar, Priya Sharma, Amit Patel';
  showToast('Sample data loaded. Click Analyze to proceed.', 'success');
}