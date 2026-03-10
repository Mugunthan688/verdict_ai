/**
 * dashboard.js
 * Reads analysis result from sessionStorage → populates all dashboard sections.
 * Compatible with both live backend response and mock data from upload.js.
 */

const API_BASE = 'http://localhost:8000';

/* ── Helpers ──────────────────────────────────────────────── */
function showToast(message, type = 'info') {
  const container = document.getElementById('toast-container');
  const toast = document.createElement('div');
  const icons = { success: '✅', error: '❌', info: 'ℹ️' };
  toast.className = `toast ${type}`;
  toast.innerHTML = `<span>${icons[type]}</span><span>${message}</span>`;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 4500);
}

function fmt(num) {
  if (num == null) return '—';
  if (Math.abs(num) >= 1e7) return '₹' + (num / 1e7).toFixed(2) + 'Cr';
  if (Math.abs(num) >= 1e5) return '₹' + (num / 1e5).toFixed(1) + 'L';
  return '₹' + num.toLocaleString('en-IN');
}

function fmtRatio(val) {
  if (val == null) return '—';
  return parseFloat(val).toFixed(2) + 'x';
}

function verdictColor(v) {
  const map = { STRONG: 'emerald', MODERATE: 'amber', WEAK: 'red' };
  return map[v] || 'cyan';
}

function riskColor(r) {
  const map = { CLEAR: 'emerald', LOW: 'cyan', MEDIUM: 'amber', HIGH: 'red', CRITICAL: 'red' };
  return map[r] || 'cyan';
}

function setProgressBar(barId, valId, score) {
  setTimeout(() => {
    const bar = document.getElementById(barId);
    const val = document.getElementById(valId);
    if (bar) bar.style.width = score + '%';
    if (val) val.textContent = score;
  }, 100);
}

function setRingProgress(fillId, numId, score) {
  const circumference = 283;
  setTimeout(() => {
    const fill = document.getElementById(fillId);
    const num  = document.getElementById(numId);
    if (fill) fill.style.strokeDashoffset = circumference - (circumference * score / 100);
    if (num) animateCounter(num, score);
  }, 200);
}

function animateCounter(el, target) {
  let current = 0;
  const step = target / 40;
  const interval = setInterval(() => {
    current = Math.min(current + step, target);
    el.textContent = Math.round(current);
    if (current >= target) clearInterval(interval);
  }, 20);
}

/* ── Verdict Badge ────────────────────────────────────────── */
function buildVerdictBadge(verdict) {
  const map = {
    STRONG:   { cls: 'badge-strong',   icon: '✅' },
    MODERATE: { cls: 'badge-moderate', icon: '⚠️' },
    WEAK:     { cls: 'badge-weak',     icon: '❌' },
  };
  return map[verdict] || { cls: 'badge-moderate', icon: '—' };
}

/* ── Header ───────────────────────────────────────────────── */
function populateHeader(data) {
  const { company, sector, verdict: verdictObj, timestamp } = data;
  const verdict = verdictObj?.verdict?.verdict || 'MODERATE';
  const composite = verdictObj?.verdict?.composite_score ?? '—';
  const decision  = verdictObj?.verdict?.recommendation?.decision ?? '—';

  document.getElementById('dash-company-name').textContent = company;
  document.getElementById('dash-sector').textContent = sector || '—';
  document.getElementById('dash-time').textContent = timestamp
    ? new Date(timestamp).toLocaleTimeString() : '—';

  const scoreEl = document.getElementById('dash-verdict-label');
  scoreEl.textContent = verdict;
  scoreEl.className = `verdict-score ${verdict.toLowerCase()}`;

  document.getElementById('dash-decision').textContent = decision;

  const { cls, icon } = buildVerdictBadge(verdict);
  const badgeEl = document.getElementById('dash-verdict-badge');
  badgeEl.className = `badge ${cls}`;
  badgeEl.textContent = `${icon} ${verdict}`;
}

/* ── Metrics Row ──────────────────────────────────────────── */
function populateMetrics(data) {
  const gt      = data.analysis?.golden_triangle || {};
  const pulse   = data.analysis?.pulse_signals   || {};
  const stress  = data.analysis?.stress_test     || {};
  const verdict = data.verdict?.verdict          || {};

  const composite = verdict.composite_score ?? gt.overall_score ?? '—';
  const stressV   = stress.overall_verdict?.verdict ?? '—';

  document.getElementById('metric-composite').textContent = composite !== '—' ? composite : '—';
  document.getElementById('metric-gt').textContent = gt.overall_score ?? '—';
  document.getElementById('metric-signals').textContent = pulse.signal_count ?? 0;

  const svEl = document.getElementById('metric-stress-v');
  svEl.textContent = stressV;
  const svColors = { PASS: 'emerald', CONDITIONAL: 'amber', WATCH: 'amber', REJECT: 'red', UNAVAILABLE: '' };
  svEl.className = `metric-value ${svColors[stressV] || ''}`;
}

/* ── Golden Triangle ──────────────────────────────────────── */
function populateGoldenTriangle(gt) {
  if (!gt) return;
  const { profitability_score: prof = 0, liquidity_score: liq = 0,
          leverage_score: lev = 0, overall_score: overall = 0, verdict = '—' } = gt;

  setRingProgress('gt-ring-fill', 'gt-overall-num', overall);
  setProgressBar('gt-prof-bar', 'gt-prof-val', prof);
  setProgressBar('gt-liq-bar',  'gt-liq-val',  liq);
  setProgressBar('gt-lev-bar',  'gt-lev-val',  lev);

  document.getElementById('gt-verdict-text').textContent = verdict;

  const badge = document.getElementById('gt-badge');
  const score = overall;
  if (score >= 70)      { badge.className = 'badge badge-strong';   badge.textContent = '✅ Strong'; }
  else if (score >= 45) { badge.className = 'badge badge-moderate'; badge.textContent = '⚠️ Moderate'; }
  else                  { badge.className = 'badge badge-weak';     badge.textContent = '❌ Weak'; }
}

/* ── Pulse Signals ────────────────────────────────────────── */
function populatePulseSignals(pulse) {
  if (!pulse) return;
  const { risk_level = 'CLEAR', signal_count = 0, risk_signals = [] } = pulse;

  document.getElementById('pulse-signal-count').textContent = signal_count;

  const rlEl = document.getElementById('pulse-risk-level-val');
  rlEl.textContent = risk_level;
  const rlColors = { CLEAR: 'var(--emerald)', LOW: 'var(--cyan)', MEDIUM: 'var(--amber)', HIGH: 'var(--red)', CRITICAL: 'var(--red)' };
  rlEl.style.color = rlColors[risk_level] || 'var(--cyan)';

  const badge = document.getElementById('pulse-risk-badge');
  const bClass = { CLEAR:'badge-clear', LOW:'badge-clear', MEDIUM:'badge-medium', HIGH:'badge-high', CRITICAL:'badge-critical' };
  badge.className = `badge ${bClass[risk_level] || 'badge-medium'}`;
  badge.textContent = risk_level;

  const list = document.getElementById('pulse-signals-list');
  if (signal_count === 0) {
    list.innerHTML = `<div class="no-signals"><span class="check-big">✅</span>No risk signals detected</div>`;
    return;
  }
  list.innerHTML = risk_signals.map(s => `
    <div class="signal-item ${s.severity}">
      <div class="signal-dot"></div>
      <div>
        <div class="signal-name">${s.signal}</div>
        <div class="signal-msg">${s.message}</div>
        ${s.gap_pct != null ? `<div class="signal-msg" style="color:var(--text-muted);margin-top:3px;">Gap: ${s.gap_pct}%</div>` : ''}
      </div>
    </div>
  `).join('');
}

/* ── Stress Test Table ────────────────────────────────────── */
function populateStressTest(stress) {
  if (!stress) return;

  const rows = [
    { name: 'DSCR',              data: stress.dscr },
    { name: 'Interest Coverage', data: stress.interest_coverage },
    { name: 'Leverage Ratio',    data: stress.leverage_ratio },
    { name: 'Cash Flow Adequacy',data: stress.cash_flow_adequacy },
  ];

  const tbody = document.getElementById('stress-table-body');
  tbody.innerHTML = rows.map(r => `
    <tr>
      <td>${r.name}</td>
      <td class="mono">${r.data?.value != null ? r.data.value : '—'}</td>
      <td><span class="rating-chip ${r.data?.rating || 'UNAVAILABLE'}">${r.data?.rating || 'N/A'}</span></td>
    </tr>
  `).join('');

  // Stress verdict badge
  const sv = stress.overall_verdict?.verdict || '—';
  const svBadge = document.getElementById('stress-verdict-badge');
  const svMap = { PASS: 'badge-strong', CONDITIONAL: 'badge-moderate', WATCH: 'badge-moderate', REJECT: 'badge-weak' };
  svBadge.className = `badge ${svMap[sv] || 'badge-moderate'}`;
  svBadge.textContent = sv;

  // Shock row
  const shock = stress.revenue_shock || {};
  document.getElementById('shock-pct-display').textContent = (shock.shock_percent ?? 20) + '%';
  document.getElementById('shock-ebitda-display').textContent = shock.post_shock_ebitda != null ? fmt(shock.post_shock_ebitda) : '—';
  document.getElementById('shock-survival-display').textContent = shock.survival || '—';

  // Store raw stress data for slider
  window._stressData = stress;
}

/* ── Recommendation ───────────────────────────────────────── */
function populateRecommendation(verdictObj) {
  if (!verdictObj?.verdict) return;
  const rec = verdictObj.verdict.recommendation || {};
  const decision = rec.decision || '—';

  const box = document.getElementById('recommendation-box');
  const decisionClassMap = {
    'APPROVE':                'approve',
    'APPROVE WITH CONDITIONS':'conditional',
    'REJECT':                 'reject',
  };
  box.className = `recommendation-box ${decisionClassMap[decision] || 'conditional'}`;

  document.getElementById('rec-decision').textContent = decision;
  document.getElementById('rec-summary').textContent  = rec.summary || '—';

  const conditions = rec.conditions || [];
  const condList = document.getElementById('rec-conditions');
  condList.innerHTML = conditions.map(c => `<li>${c}</li>`).join('');

  // Pillar breakdown
  const pillarEl = document.getElementById('pillar-breakdown');
  const pillars  = verdictObj.verdict.pillar_breakdown || {};
  const labels   = {
    golden_triangle: { name: 'Golden Triangle', icon: '△' },
    stress_test:     { name: 'Stress Test',     icon: '🔥' },
    pulse_signals:   { name: 'Pulse Signals',   icon: '⚡' },
    network_graph:   { name: 'Network Graph',   icon: '🕸️' },
  };

  pillarEl.innerHTML = Object.entries(pillars).map(([key, val]) => {
    const score = val.score ?? '—';
    const weight = val.weight != null ? `${(val.weight * 100).toFixed(0)}%` : '';
    const color = score >= 70 ? 'var(--emerald)' : score >= 45 ? 'var(--amber)' : 'var(--red)';
    const info  = labels[key] || { name: key, icon: '◎' };
    return `
      <div style="background:var(--bg-input);border:1px solid var(--border);border-radius:var(--radius-sm);padding:16px;text-align:center;">
        <div style="font-size:1.4rem;margin-bottom:6px;">${info.icon}</div>
        <div style="font-family:'Space Mono',monospace;font-size:1.4rem;font-weight:700;color:${color};line-height:1;">${score}</div>
        <div style="font-size:0.65rem;color:var(--text-muted);text-transform:uppercase;letter-spacing:0.08em;margin-top:4px;">${info.name}</div>
        <div style="font-size:0.6rem;color:var(--text-muted);margin-top:2px;">Weight ${weight}</div>
      </div>
    `;
  }).join('');
}

/* ── Network Graph Metadata ───────────────────────────────── */
function populateNetworkMeta(networkGraph) {
  if (!networkGraph) return;
  const summary = networkGraph.summary || {};

  document.getElementById('node-count').textContent = summary.total_nodes ?? 0;
  document.getElementById('edge-count').textContent = summary.total_edges ?? 0;

  const riskLevel = summary.network_risk_level || 'CLEAR';
  const nrBadge   = document.getElementById('network-risk-badge');
  const nrMap = { CLEAR: 'badge-clear', MEDIUM: 'badge-medium', HIGH: 'badge-high' };
  nrBadge.className = `label-tag`;
  nrBadge.style.color = riskLevel === 'CLEAR' ? 'var(--emerald)' : riskLevel === 'HIGH' ? 'var(--red)' : 'var(--amber)';
  nrBadge.textContent = `Network: ${riskLevel}`;

  const flags = summary.risk_flags || [];
  const flagsEl = document.getElementById('network-flags');
  if (flags.length > 0) {
    flagsEl.style.display = 'block';
    document.getElementById('network-flags-list').innerHTML = flags.map(f => `
      <span class="badge badge-high" style="font-size:0.62rem;">⚑ ${f.replace(/_/g, ' ')}</span>
    `).join('');
  }
}

/* ── Init ─────────────────────────────────────────────────── */
function initDashboard() {
  const raw = sessionStorage.getItem('verdictData');
  if (!raw) {
    showToast('No analysis data found. Loading sample data.', 'info');
    loadSampleAndRender();
    return;
  }

  try {
    const data = JSON.parse(raw);
    renderDashboard(data);
  } catch (e) {
    console.error('Failed to parse stored data:', e);
    loadSampleAndRender();
  }
}

function renderDashboard(data) {
  const overlay = document.getElementById('loading-overlay');
  overlay.classList.add('active');

  setTimeout(() => {
    try {
      populateHeader(data);
      populateMetrics(data);
      populateGoldenTriangle(data.analysis?.golden_triangle);
      populatePulseSignals(data.analysis?.pulse_signals);
      populateStressTest(data.analysis?.stress_test);
      populateRecommendation(data.verdict);
      populateNetworkMeta(data.analysis?.network_graph);

      // Hand off to graph.js
      if (typeof renderNetworkGraph === 'function') {
        renderNetworkGraph(data.analysis?.network_graph);
      }

      // Hand off to stress_slider.js
      if (typeof initStressSlider === 'function') {
        initStressSlider(data.analysis?.stress_test);
      }

      document.getElementById('footer-time').textContent =
        'Generated: ' + (data.timestamp ? new Date(data.timestamp).toLocaleString() : new Date().toLocaleString());

    } catch (err) {
      console.error('Render error:', err);
      showToast('Error rendering dashboard.', 'error');
    } finally {
      overlay.classList.remove('active');
    }
  }, 500);
}

async function loadSampleAndRender() {
  // Build sample data inline for demo when no sessionStorage data
  const sampleData = {
    company: 'Acme Manufacturing Pvt Ltd',
    sector: 'manufacturing',
    timestamp: new Date().toISOString(),
    analysis: {
      golden_triangle: {
        profitability_score: 85, liquidity_score: 72, leverage_score: 80,
        overall_score: 79, verdict: 'STRONG — Low Credit Risk',
      },
      pulse_signals: {
        risk_level: 'MEDIUM', signal_count: 1,
        risk_signals: [{
          signal: 'BANK_GST_DIVERGENCE', severity: 'MEDIUM',
          message: 'Bank credits deviate 5% from GST revenue.',
          gap_pct: 5.0,
        }],
      },
      stress_test: {
        dscr:               { value: 3.75, rating: 'STRONG',    description: '' },
        interest_coverage:  { value: 3.75, rating: 'STRONG',    description: '' },
        leverage_ratio:     { value: 0.83, rating: 'LOW',       description: '' },
        cash_flow_adequacy: { value: 1.84, rating: 'STRONG',    description: '' },
        revenue_shock: { shock_percent: 20, post_shock_ebitda: 14400000, survival: 'RESILIENT' },
        overall_verdict: { verdict: 'PASS', description: 'All stress metrics are healthy.' },
      },
      network_graph: {
        nodes: [
          { id: 'c1',  label: 'Acme Manufacturing Pvt Ltd', type: 'COMPANY',   risk_flags: [], metadata: { is_root: true } },
          { id: 'd1',  label: 'Rajesh Kumar',               type: 'DIRECTOR',  risk_flags: [], metadata: {} },
          { id: 'd2',  label: 'Priya Sharma',               type: 'DIRECTOR',  risk_flags: [], metadata: {} },
          { id: 'd3',  label: 'Amit Patel',                 type: 'DIRECTOR',  risk_flags: [], metadata: {} },
          { id: 'rp1', label: 'Acme Exports Pvt Ltd',       type: 'RELATED_PARTY', risk_flags: [], metadata: {} },
          { id: 'a1',  label: 'Plot 14, Industrial Estate, Pune', type: 'ADDRESS', risk_flags: [], metadata: {} },
        ],
        edges: [
          { source: 'd1',  target: 'c1',  type: 'DIRECTS',       weight: 1 },
          { source: 'd2',  target: 'c1',  type: 'DIRECTS',       weight: 1 },
          { source: 'd3',  target: 'c1',  type: 'DIRECTS',       weight: 1 },
          { source: 'c1',  target: 'rp1', type: 'RELATED_TO',    weight: 0.8 },
          { source: 'c1',  target: 'a1',  type: 'REGISTERED_AT', weight: 0.5 },
        ],
        summary: {
          total_nodes: 6, total_edges: 5,
          risk_flags: [], risk_flag_count: 0,
          network_risk_level: 'CLEAR',
        },
      },
    },
    verdict: {
      verdict: {
        verdict: 'STRONG', composite_score: 82,
        hard_stop_triggered: false, hard_stop_reasons: [],
        cibil_adjustment: { points: 8, reason: 'Excellent CIBIL score.' },
        recommendation: {
          verdict: 'STRONG',
          decision: 'APPROVE',
          composite_score: 82,
          summary: 'The borrower demonstrates strong financial health, low operational risk, and adequate debt serviceability.',
          conditions: [],
          monitoring: 'Quarterly financial review.',
        },
        pillar_breakdown: {
          golden_triangle: { score: 79, weight: 0.35 },
          stress_test:     { score: 100, weight: 0.30 },
          pulse_signals:   { score: 55, weight: 0.20 },
          network_graph:   { score: 100, weight: 0.15 },
        },
      },
    },
  };

  renderDashboard(sampleData);
}

// Boot
document.addEventListener('DOMContentLoaded', initDashboard);