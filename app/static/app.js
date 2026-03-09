const banner = document.getElementById('banner');
const runtimeEl = document.getElementById('runtime');
const dqEl = document.getElementById('dq');
const signalSummaryEl = document.getElementById('signalSummary');
const marketsEl = document.getElementById('markets');
const signalsEl = document.getElementById('signals');
const searchEl = document.getElementById('search');
const syncBtn = document.getElementById('syncBtn');
const refreshSignalsBtn = document.getElementById('refreshSignalsBtn');

let ws = null;
let fallbackTimer = null;

function setBanner(status, text) {
  banner.className = `banner ${status}`;
  banner.textContent = text;
}

async function fetchJson(path, options) {
  const res = await fetch(path, options);
  const data = await res.json();
  return { ok: res.ok, status: res.status, data };
}

async function refreshAll() {
  const [runtime, dq, markets, signals, signalSummary] = await Promise.all([
    fetchJson('/monitor/runtime'),
    fetchJson('/monitor/data-quality'),
    fetchJson('/markets?active_only=true&search=' + encodeURIComponent(searchEl.value || '')),
    fetchJson('/signals?limit=25'),
    fetchJson('/monitor/signals-summary'),
  ]);
  runtimeEl.textContent = JSON.stringify(runtime.data, null, 2);
  dqEl.textContent = JSON.stringify(dq.data, null, 2);
  signalSummaryEl.textContent = JSON.stringify(signalSummary.data, null, 2);
  renderMarkets(markets.data || []);
  renderSignals(signals.data || []);
  const failed = dq.data?.signal_blockers?.no_live_markets;
  const degraded = dq.data?.signal_blockers?.no_fresh_markets;
  if (failed) setBanner('failed', 'No live markets available');
  else if (degraded) setBanner('degraded', 'Using stale local cache');
  else setBanner('healthy', 'Healthy');
}

function renderMarkets(rows) {
  marketsEl.innerHTML = rows.map(m => `
    <tr>
      <td>${escapeHtml(m.question || '')}</td>
      <td>${escapeHtml(m.category || '')}</td>
      <td>${escapeHtml(m.asset_id || '')}</td>
      <td>${formatNumber(m.volume_24h)}</td>
      <td>${escapeHtml(m.last_sync_at || '')}</td>
    </tr>
  `).join('');
}

function renderSignals(rows) {
  signalsEl.innerHTML = rows.map(s => `
    <tr>
      <td>${escapeHtml(s.market_id || '')}</td>
      <td>${escapeHtml(s.signal_name || '')}</td>
      <td>${Number(s.score || 0).toFixed(4)}</td>
      <td>${Number(s.confidence || 0).toFixed(4)}</td>
      <td>${escapeHtml(s.explanation || '')}</td>
    </tr>
  `).join('');
}

function escapeHtml(value) {
  return String(value).replace(/[&<>\"]/g, s => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[s]));
}

function formatNumber(v) {
  return v == null ? '-' : Number(v).toLocaleString();
}

function startFallback() {
  if (fallbackTimer) return;
  const tick = async () => {
    await refreshAll();
    fallbackTimer = window.setTimeout(tick, 15000);
  };
  fallbackTimer = window.setTimeout(tick, 15000);
}

function stopFallback() {
  if (fallbackTimer) {
    window.clearTimeout(fallbackTimer);
    fallbackTimer = null;
  }
}

function connectWs() {
  const proto = window.location.protocol === 'https:' ? 'wss' : 'ws';
  ws = new WebSocket(`${proto}://${window.location.host}/ws`);
  ws.onopen = () => { stopFallback(); setBanner('healthy', 'Connected'); };
  ws.onmessage = async (event) => {
    const msg = JSON.parse(event.data);
    if (msg.type === 'snapshot') {
      runtimeEl.textContent = JSON.stringify(msg.payload.runtime, null, 2);
      dqEl.textContent = JSON.stringify(msg.payload.data_quality, null, 2);
      signalSummaryEl.textContent = JSON.stringify(msg.payload.signal_summary, null, 2);
      await refreshAll();
    }
  };
  ws.onclose = () => {
    setBanner('degraded', 'Realtime unavailable, using slow fallback');
    startFallback();
    window.setTimeout(connectWs, 2500);
  };
  ws.onerror = () => {
    try { ws.close(); } catch (_) {}
  };
}

syncBtn.addEventListener('click', async () => {
  setBanner('loading', 'Syncing markets…');
  const result = await fetchJson('/admin/sync-markets', { method: 'POST' });
  if (result.data.status === 'failed') setBanner('failed', result.data.reason || 'Sync failed');
  else if (result.data.status === 'degraded') setBanner('degraded', result.data.reason || 'Sync degraded');
  else setBanner('healthy', `Synced ${result.data.markets_synced} markets`);
  await refreshAll();
});

refreshSignalsBtn.addEventListener('click', async () => {
  setBanner('loading', 'Refreshing signals…');
  const result = await fetchJson('/admin/refresh-signals', { method: 'POST' });
  if (result.data.status === 'degraded') setBanner('degraded', 'No fresh markets for signals');
  else setBanner('healthy', `Refreshed ${result.data.signals_created || 0} signals`);
  await refreshAll();
});

searchEl.addEventListener('input', () => { refreshAll(); });

refreshAll();
connectWs();
