/**
 * graph.js — Fixed network graph renderer
 * Uses ResizeObserver + getBoundingClientRect for reliable dimensions.
 * Nodes placed on fixed arcs, no overlap, labels with pill backgrounds.
 */

const NODE_COLORS = {
  COMPANY:       '#00d4ff',
  DIRECTOR:      '#00e5a0',
  RELATED_PARTY: '#ffab00',
  ADDRESS:       '#a78bfa',
  TRANSACTION:   '#fb923c',
};
const NODE_RADIUS = {
  COMPANY: 40, DIRECTOR: 26, RELATED_PARTY: 28, ADDRESS: 24, TRANSACTION: 24,
};
const NODE_ICONS = {
  COMPANY: '🏢', DIRECTOR: '👤', RELATED_PARTY: '🔗', ADDRESS: '📍', TRANSACTION: '💳',
};
const EDGE_COLORS = {
  DIRECTS: '#00e5a0', RELATED_TO: '#ffab00', REGISTERED_AT: '#a78bfa', TRANSACTS_WITH: '#fb923c',
};

function ns(tag, attrs) {
  const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
  Object.entries(attrs || {}).forEach(([k, v]) => el.setAttribute(k, v));
  return el;
}

function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }

/* ── Place a group of nodes evenly on an arc ──────────────── */
function arcPlace(nodes, pos, cx, cy, r, a0, a1) {
  if (!nodes.length) return;
  nodes.forEach((n, i) => {
    const t   = nodes.length === 1 ? 0.5 : i / (nodes.length - 1);
    const deg = a0 + t * (a1 - a0);
    const rad = deg * Math.PI / 180;
    pos[n.id] = { ...n, x: cx + r * Math.cos(rad), y: cy + r * Math.sin(rad) };
  });
}

/* ── Simple repulsion pass to remove overlap ──────────────── */
function repel(pos, W, H, iters) {
  const ids = Object.keys(pos);
  for (let it = 0; it < iters; it++) {
    for (let a = 0; a < ids.length; a++) {
      for (let b = a + 1; b < ids.length; b++) {
        const pa = pos[ids[a]], pb = pos[ids[b]];
        if (pa.type === 'COMPANY' || pb.type === 'COMPANY') continue;
        const dx = pa.x - pb.x, dy = pa.y - pb.y;
        const d  = Math.sqrt(dx * dx + dy * dy) || 0.01;
        const min = 100;
        if (d < min) {
          const f = (min - d) / d * 0.6;
          pa.x += dx * f; pa.y += dy * f;
          pb.x -= dx * f; pb.y -= dy * f;
        }
      }
    }
    ids.forEach(id => {
      if (pos[id].type === 'COMPANY') return;
      pos[id].x = clamp(pos[id].x, 80, W - 80);
      pos[id].y = clamp(pos[id].y, 70, H - 70);
    });
  }
}

/* ── Build layout given actual pixel dimensions ───────────── */
function layout(nodes, edges, W, H) {
  const cx = W / 2, cy = H / 2;
  const pos = {};

  const byType = {};
  nodes.forEach(n => { (byType[n.type] = byType[n.type] || []).push(n); });

  // Company always at center
  (byType['COMPANY'] || []).forEach(n => { pos[n.id] = { ...n, x: cx, y: cy }; });

  // Ring radii — use % of smallest dimension so it always fills
  const r1 = Math.min(W, H) * 0.33;   // inner ring
  const r2 = Math.min(W, H) * 0.46;   // outer ring

  arcPlace(byType['DIRECTOR']      || [], pos, cx, cy, r1, -150, -30);
  arcPlace(byType['RELATED_PARTY'] || [], pos, cx, cy, r1,   30, 150);
  arcPlace(byType['ADDRESS']       || [], pos, cx, cy, r2,  160, 200);
  arcPlace(byType['TRANSACTION']   || [], pos, cx, cy, r2,  -20,  20);

  repel(pos, W, H, 180);
  return pos;
}

/* ── Draw everything ──────────────────────────────────────── */
function draw(container, networkData) {
  container.innerHTML = '';

  if (!networkData) { container.innerHTML = empty('No network data'); return; }
  const nodes = networkData.nodes || [], edges = networkData.edges || [];
  if (!nodes.length) { container.innerHTML = empty('No entities to display'); return; }

  // Reliable dimensions
  const rect = container.getBoundingClientRect();
  const W = rect.width  > 100 ? rect.width  : 900;
  const H = 500;
  container.style.height = H + 'px';

  const svg = ns('svg', { width: '100%', height: H, viewBox: `0 0 ${W} ${H}` });

  /* defs */
  const defs = ns('defs');

  Object.entries(EDGE_COLORS).forEach(([type, color]) => {
    const m = ns('marker', { id: `a-${type}`, markerWidth: 10, markerHeight: 7, refX: 9, refY: 3.5, orient: 'auto' });
    m.appendChild(ns('polygon', { points: '0 0,10 3.5,0 7', fill: color, opacity: 0.9 }));
    defs.appendChild(m);
  });

  const gf = ns('filter', { id: 'glow', x: '-60%', y: '-60%', width: '220%', height: '220%' });
  const gb = ns('feGaussianBlur', { stdDeviation: '6', result: 'blur' });
  const gm = ns('feMerge');
  gm.appendChild(ns('feMergeNode', { in: 'blur' }));
  gm.appendChild(ns('feMergeNode', { in: 'SourceGraphic' }));
  gf.appendChild(gb); gf.appendChild(gm);
  defs.appendChild(gf);
  svg.appendChild(defs);

  svg.appendChild(ns('rect', { width: W, height: H, fill: 'rgba(6,13,26,0.6)', rx: 12 }));

  const pos = layout(nodes, edges, W, H);

  /* ── edges ── */
  const eg = ns('g');
  edges.forEach(e => {
    const ps = pos[e.source], pt = pos[e.target];
    if (!ps || !pt) return;
    const color = EDGE_COLORS[e.type] || '#445';
    const dx = pt.x - ps.x, dy = pt.y - ps.y, d = Math.sqrt(dx*dx + dy*dy) || 1;
    const rS = (NODE_RADIUS[ps.type] || 24) + 5;
    const rT = (NODE_RADIUS[pt.type] || 24) + 10;
    const x1 = ps.x + dx/d*rS, y1 = ps.y + dy/d*rS;
    const x2 = pt.x - dx/d*rT, y2 = pt.y - dy/d*rT;

    eg.appendChild(ns('line', {
      x1, y1, x2, y2, stroke: color,
      'stroke-width': 1.8, 'stroke-opacity': 0.5,
      'marker-end': `url(#a-${e.type})`,
    }));

    // Edge label
    const el = ns('text', {
      x: (x1+x2)/2, y: (y1+y2)/2 - 7,
      'text-anchor': 'middle', fill: color,
      'font-size': 8, 'font-family': "'Space Mono',monospace", opacity: 0.6,
    });
    el.textContent = (e.type || '').replace(/_/g, ' ');
    eg.appendChild(el);
  });
  svg.appendChild(eg);

  /* ── tooltip ── */
  const tip = document.createElement('div');
  tip.style.cssText = 'position:absolute;background:#0b1628;border:1px solid rgba(0,212,255,.45);color:#e8f0fe;padding:10px 14px;border-radius:10px;font-size:.72rem;font-family:"Space Mono",monospace;pointer-events:none;display:none;z-index:300;max-width:240px;box-shadow:0 8px 32px rgba(0,0,0,.7);line-height:1.7';
  container.style.position = 'relative';
  container.appendChild(tip);

  /* ── nodes ── */
  const ng = ns('g');

  nodes.forEach(n => {
    const p = pos[n.id]; if (!p) return;
    const color  = NODE_COLORS[n.type]  || '#94a3b8';
    const radius = NODE_RADIUS[n.type]  || 24;
    const isRoot = n.type === 'COMPANY';
    const hasFlag = n.risk_flags && n.risk_flags.length;

    const g = ns('g', { transform: `translate(${p.x},${p.y})`, style: 'cursor:pointer' });

    // Decorative rings for company
    if (isRoot) {
      [radius+18, radius+32].forEach((r, i) => {
        g.appendChild(ns('circle', {
          r, fill: 'none', stroke: color,
          'stroke-width': i === 0 ? 1 : 0.5,
          'stroke-opacity': i === 0 ? 0.22 : 0.1,
          'stroke-dasharray': i === 0 ? '6 5' : '3 8',
        }));
      });
    }

    // Risk halo
    if (hasFlag) {
      g.appendChild(ns('circle', { r: radius+9, fill:'none', stroke:'#ff3d6b', 'stroke-width':2, 'stroke-opacity':0.7, 'stroke-dasharray':'4 3' }));
    }

    // Soft glow aura
    g.appendChild(ns('circle', { r: radius+6, fill: color, opacity: 0.09 }));

    // Main circle
    const circle = ns('circle', {
      r: radius,
      fill: isRoot ? 'rgba(0,212,255,0.14)' : color + '22',
      stroke: color, 'stroke-width': isRoot ? 2.5 : 2,
      filter: isRoot ? 'url(#glow)' : '',
    });
    g.appendChild(circle);

    // Emoji icon
    const icon = ns('text', {
      'text-anchor': 'middle', 'dominant-baseline': 'central',
      'font-size': isRoot ? 20 : 14, y: 0,
    });
    icon.textContent = NODE_ICONS[n.type] || '◎';
    g.appendChild(icon);

    /* label with pill */
    const ltext = n.label && n.label.length > (isRoot ? 22 : 14)
      ? n.label.slice(0, isRoot ? 22 : 14) + '…' : (n.label || '');
    const lY = radius + 18;
    const pw = ltext.length * (isRoot ? 6.4 : 5.8) + 16;

    g.appendChild(ns('rect', {
      x: -(pw/2), y: lY - 13,
      width: pw, height: 16, rx: 5,
      fill: '#060d1a', opacity: 0.88,
    }));
    const lbl = ns('text', {
      'text-anchor': 'middle', 'dominant-baseline': 'hanging',
      y: lY - 11,
      fill: isRoot ? '#00d4ff' : '#d4e8ff',
      'font-size': isRoot ? 11 : 9.5,
      'font-family': "'Space Mono',monospace",
      'font-weight': isRoot ? 'bold' : 'normal',
    });
    lbl.textContent = ltext;
    g.appendChild(lbl);

    /* type sub-label */
    const stext = (n.type || '').replace(/_/g, ' ');
    const sw = stext.length * 5 + 10;
    const sY = lY + 8;
    g.appendChild(ns('rect', { x: -(sw/2), y: sY - 2, width: sw, height: 12, rx: 3, fill: '#060d1a', opacity: 0.75 }));
    const sub = ns('text', {
      'text-anchor': 'middle', 'dominant-baseline': 'hanging',
      y: sY, fill: color, 'font-size': 7.5,
      'font-family': "'Space Mono',monospace", opacity: 0.72,
    });
    sub.textContent = stext;
    g.appendChild(sub);

    /* hover tooltip */
    g.addEventListener('mouseenter', () => {
      const flags = hasFlag ? `<br><span style="color:#ff3d6b">⚑ ${n.risk_flags.join(', ')}</span>` : '';
      tip.innerHTML = `<div style="color:${color};font-weight:700;margin-bottom:3px">${n.label}</div><div style="color:#8fa8c8">${stext}</div>${flags}`;
      tip.style.display = 'block';
      let tx = p.x + radius + 18, ty = p.y - 28;
      if (tx + 240 > W) tx = p.x - radius - 258;
      if (ty < 0) ty = 10;
      tip.style.left = tx + 'px'; tip.style.top = ty + 'px';
    });
    g.addEventListener('mouseleave', () => { tip.style.display = 'none'; });
    g.addEventListener('click', () => {
      circle.setAttribute('r', radius * 1.28);
      setTimeout(() => circle.setAttribute('r', radius), 220);
    });

    ng.appendChild(g);
  });

  svg.appendChild(ng);
  container.appendChild(svg);
}

function empty(msg) {
  return `<div style="display:flex;align-items:center;justify-content:center;height:100%;color:#4a6080;font-family:'Space Mono',monospace;font-size:.75rem">${msg}</div>`;
}

/* ── Public entry point ───────────────────────────────────── */
function renderNetworkGraph(networkData) {
  const container = document.getElementById('network-canvas');
  if (!container) return;

  // Wait until the element is actually painted and has width
  function attempt(tries) {
    const rect = container.getBoundingClientRect();
    if (rect.width > 100 || tries <= 0) {
      draw(container, networkData);
    } else {
      setTimeout(() => attempt(tries - 1), 80);
    }
  }
  attempt(15);
}

window.renderNetworkGraph = renderNetworkGraph;