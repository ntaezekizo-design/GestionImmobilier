/* ═══════════════════════════════════════════════════════
   SIG Cadastral Burundi — JavaScript
   ═══════════════════════════════════════════════════════ */

/* Horloge */
const pad = v => String(v).padStart(2,'0');
const DAYS = ['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];

function tick() {
  const n = new Date();
  const d = document.getElementById('clkDate');
  const t = document.getElementById('clkTime');
  if (d) d.textContent = 
    `${DAYS[n.getDay()]} ${pad(n.getDate())}/${pad(n.getMonth()+1)}/${n.getFullYear()} `;
  if (t) t.textContent = 
    `${pad(n.getHours())}:${pad(n.getMinutes())}:${pad(n.getSeconds())}`;
}
tick();
setInterval(tick, 1000);

/* Triplets RDF */
(async () => {
  try {
    const r = await fetch('/api/stats');
    if (!r.ok) return;
    const d = await r.json();
    const n = (d.total_triplets || 0).toLocaleString('fr');
    ['topTriplets','footTriplets'].forEach(id => {
      const el = document.getElementById(id);
      if (el) el.textContent = n;
    });
  } catch {}
})();

/* ═══ SIDEBAR TOGGLE ═══ */
let sidebarCollapsed = localStorage.getItem('sidebarCollapsed') === 'true';

function toggleSidebar() {
  const sb = document.getElementById('sidebar');
  const mw = document.getElementById('mainWrap');
  const sf = document.querySelector('.site-footer');
  const tb = document.querySelector('.topbar-brand');
  
  sidebarCollapsed = !sidebarCollapsed;
  localStorage.setItem('sidebarCollapsed', sidebarCollapsed);
  
  if (sidebarCollapsed) {
    sb?.classList.add('collapsed');
    mw?.classList.add('sidebar-collapsed');
    sf?.classList.add('sidebar-collapsed');
    tb?.closest('.topbar')?.classList.add('sidebar-collapsed');
  } else {
    sb?.classList.remove('collapsed');
    mw?.classList.remove('sidebar-collapsed');
    sf?.classList.remove('sidebar-collapsed');
    tb?.closest('.topbar')?.classList.remove('sidebar-collapsed');
  }
}

// Initialiser l'état collapsed au chargement
document.addEventListener('DOMContentLoaded', () => {
  const sb = document.getElementById('sidebar');
  const mw = document.getElementById('mainWrap');
  const sf = document.querySelector('.site-footer');
  const tb = document.querySelector('.topbar-brand');
  
  if (sidebarCollapsed) {
    sb?.classList.add('collapsed');
    mw?.classList.add('sidebar-collapsed');
    sf?.classList.add('sidebar-collapsed');
    tb?.closest('.topbar')?.classList.add('sidebar-collapsed');
  }
  
  // Ajouter data-tooltip aux items sidebar
  document.querySelectorAll('.sb-item').forEach(el => {
    const span = el.querySelector('span:not(.sb-badge)');
    if (span && !el.getAttribute('data-tooltip')) {
      el.setAttribute('data-tooltip', span.textContent.trim());
    }
  });
});

/* ═══ SOUS-MENU COLLAPSIBLE ═══ */
function toggleSub(el) {
  const sub = el.nextElementSibling;
  if (!sub || !sub.classList.contains('sb-sub')) return;
  el.classList.toggle('open');
  sub.classList.toggle('open');
}

/* ═══ FERMER SIDEBAR MOBILE EN CLIQUANT DEHORS ═══ */
document.addEventListener('click', e => {
  if (window.innerWidth > 768) return;
  const sb = document.getElementById('sidebar');
  if (sb && !sb.contains(e.target) && !e.target.closest('[onclick="toggleSidebar()"]')) {
    sb.classList.remove('open');
  }
});

/* ═══ GRAPHES / CHARTS ═══ */
function initChart(canvasId, type, data, options = {}) {
  const canvas = document.getElementById(canvasId);
  if (!canvas || typeof Chart === 'undefined') return;
  
  return new Chart(canvas, {
    type,
    data,
    options: {
      responsive: true,
      maintainAspectRatio: false,
      ...options
    }
  });
}

/* ═══ GNN INTEGRATION (placeholder) ═══ */
class GNNAnalyzer {
  constructor(graphData) {
    this.graphData = graphData;
  }
  
  /* Analyse de centralité de nœud */
  async analyzeNodeCentrality() {
    // Sera implémenté avec une API backend
    return fetch('/api/gnn/centrality', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(this.graphData)
    }).then(r => r.json()).catch(e => console.error('GNN error:', e));
  }
  
  /* Détection de communautés */
  async detectCommunities() {
    return fetch('/api/gnn/communities', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(this.graphData)
    }).then(r => r.json()).catch(e => console.error('GNN error:', e));
  }
  
  /* Prédiction de liens (link prediction) */
  async predictLinks() {
    return fetch('/api/gnn/link-prediction', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(this.graphData)
    }).then(r => r.json()).catch(e => console.error('GNN error:', e));
  }
  
  /* Classification de nœuds */
  async classifyNodes() {
    return fetch('/api/gnn/node-classification', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(this.graphData)
    }).then(r => r.json()).catch(e => console.error('GNN error:', e));
  }
}

window.GNNAnalyzer = GNNAnalyzer;
