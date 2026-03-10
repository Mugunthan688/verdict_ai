/**
 * stress_slider.js
 * Interactive stress simulation sliders for dashboard.html.
 * Reads base stress_test data → re-calculates metrics on slider change.
 */

// Base financial data injected by dashboard.js via initStressSlider()
let _baseStress = null;
let _baseEbitda = null;
let _baseDebt   = null;
let _baseInterest = null;

/* ── Init (called by dashboard.js after data is ready) ───── */
function initStressSlider(stressData) {
  _baseStress   = stressData || null;
  _baseEbitda   = stressData?.dscr?.value && stressData?.dscr?.value !== null
    ? null  // Will be recalculated from ratio
    : null;

  // Extract raw EBITDA from revenue_shock post-shock data
  // post_shock_ebitda = ebitda * (1 - shock/100)
  const shock = stressData?.revenue_shock;
  if (shock?.post_shock_ebitda != null && shock?.shock_percent != null) {
    const factor = 1 - (shock.shock_percent / 100);
    _baseEbitda = factor > 0 ? shock.post_shock_ebitda / factor : null;
  }

  // Reconstruct debt/interest from DSCR + ICR
  if (_baseEbitda) {
    _baseDebt     = stressData?.dscr?.value    ? _baseEbitda / stressData.dscr.value    : null;
    _baseInterest = stressData?.interest_coverage?.value ? _baseEbitda / stressData.interest_coverage.value : null;
  }

  // Sync initial slider display
  updateStressSimulation();
}

/* ── Display Formatters ───────────────────────────────────── */
function fmtCr(num) {
  if (num == null || isNaN(num)) return '—';
  if (Math.abs(num) >= 1e7) return '₹' + (num / 1e7).toFixed(2) + 'Cr';
  if (Math.abs(num) >= 1e5) return '₹' + (num / 1e5).toFixed(1) + 'L';
  return '₹' + Math.round(num).toLocaleString('en-IN');
}

function survivalLabel(simEbitda, annualObligation) {
  if (!simEbitda || !annualObligation || annualObligation === 0) return { label: '—', color: 'var(--text-muted)' };
  const pct = (simEbitda / annualObligation) * 100;
  if (pct >= 70)  return { label: 'RESILIENT', color: 'var(--emerald)' };
  if (pct >= 50)  return { label: 'STABLE',    color: 'var(--cyan)' };
  if (pct >= 30)  return { label: 'VULNERABLE', color: 'var(--amber)' };
  return           { label: 'FRAGILE',   color: 'var(--red)' };
}

function dscrRating(val) {
  if (val == null) return { label: 'N/A', color: 'var(--text-muted)' };
  if (val >= 2.5)  return { label: val.toFixed(2) + 'x', color: 'var(--emerald)' };
  if (val >= 1.75) return { label: val.toFixed(2) + 'x', color: 'var(--cyan)' };
  if (val >= 1.25) return { label: val.toFixed(2) + 'x', color: 'var(--amber)' };
  if (val >= 1.0)  return { label: val.toFixed(2) + 'x', color: '#ff8c00' };
  return           { label: val.toFixed(2) + 'x', color: 'var(--red)' };
}

/* ── Main Calculation ─────────────────────────────────────── */
function updateStressSimulation() {
  const revenueShock  = parseFloat(document.getElementById('revenue-shock-slider')?.value ?? 20);
  const costIncrease  = parseFloat(document.getElementById('cost-increase-slider')?.value  ?? 0);
  const rateHikeBps   = parseFloat(document.getElementById('rate-hike-slider')?.value      ?? 0);

  // Update slider displays
  const rvDisp = document.getElementById('revenue-shock-display');
  const csDisp = document.getElementById('cost-increase-display');
  const rhDisp = document.getElementById('rate-hike-display');
  if (rvDisp) rvDisp.textContent = revenueShock + '%';
  if (csDisp) csDisp.textContent = costIncrease + '%';
  if (rhDisp) rhDisp.textContent = rateHikeBps + ' bps';

  // If we don't have base data, show defaults
  if (!_baseEbitda) {
    setSimDefaults();
    return;
  }

  // ── Simulate ──────────────────────────────────────────────
  // Revenue shock reduces EBITDA proportionally
  const shockFactor = 1 - (revenueShock / 100);

  // Cost increase reduces EBITDA by cost_increase% of revenue (approx 60% margin assumption)
  const costImpact  = _baseEbitda * (costIncrease / 100) * 0.6;

  const simEbitda = Math.max(0, _baseEbitda * shockFactor - costImpact);

  // Rate hike increases interest expense
  const simInterest = _baseInterest
    ? _baseInterest * (1 + rateHikeBps / 10000)
    : null;

  // Annual debt obligation = interest + principal (debt / 5yr)
  const annualPrincipal = _baseDebt ? _baseDebt / 5 : 0;
  const annualObligation = (simInterest || 0) + annualPrincipal;

  const simDscr = _baseDebt && _baseDebt > 0
    ? simEbitda / _baseDebt
    : null;

  const simIcr = simInterest && simInterest > 0
    ? simEbitda / simInterest
    : null;

  // ── Update UI ─────────────────────────────────────────────
  const ebitdaEl = document.getElementById('sim-ebitda');
  if (ebitdaEl) ebitdaEl.textContent = fmtCr(simEbitda);

  const dscrInfo = dscrRating(simDscr);
  const dscrEl   = document.getElementById('sim-dscr');
  if (dscrEl) {
    dscrEl.textContent  = dscrInfo.label;
    dscrEl.style.color  = dscrInfo.color;
  }

  const icrEl = document.getElementById('sim-icr');
  if (icrEl) {
    icrEl.textContent = simIcr != null ? simIcr.toFixed(2) + 'x' : '—';
    icrEl.style.color = simIcr == null ? 'var(--text-muted)'
      : simIcr >= 2.5 ? 'var(--emerald)' : simIcr >= 1.5 ? 'var(--cyan)' : 'var(--red)';
  }

  const svInfo = survivalLabel(simEbitda, annualObligation);
  const svEl   = document.getElementById('sim-survival');
  if (svEl) {
    svEl.textContent = svInfo.label;
    svEl.style.color  = svInfo.color;
  }

  // Apply color to simulated EBITDA
  const ebitdaColor = simEbitda > _baseEbitda * 0.5 ? 'var(--cyan)'
    : simEbitda > _baseEbitda * 0.25 ? 'var(--amber)' : 'var(--red)';
  if (ebitdaEl) ebitdaEl.style.color = ebitdaColor;

  // Warn if conditions become critical
  if (simDscr != null && simDscr < 1.0) {
    if (document.getElementById('sim-dscr')) {
      document.getElementById('sim-dscr').style.animation = 'badge-pulse 1.5s infinite';
    }
  }
}

function setSimDefaults() {
  const defaults = { 'sim-ebitda': '—', 'sim-dscr': '—', 'sim-icr': '—', 'sim-survival': '—' };
  Object.entries(defaults).forEach(([id, val]) => {
    const el = document.getElementById(id);
    if (el) { el.textContent = val; el.style.color = 'var(--text-muted)'; }
  });
}