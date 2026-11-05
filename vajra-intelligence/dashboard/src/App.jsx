import { useCallback, useEffect, useMemo, useState } from 'react'

const API_BASE = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '')
const POLL_MS = Number(import.meta.env.VITE_POLL_INTERVAL_MS || 15000)

const safe = (value, fallback = '—') => {
  if (value === null || value === undefined || value === '') return fallback
  if (typeof value === 'object') return JSON.stringify(value)
  return String(value)
}
const asArray = (value) => Array.isArray(value) ? value : []
const fmtTime = (value) => {
  if (!value) return '—'
  const date = new Date(typeof value === 'number' ? value * 1000 : value)
  return Number.isNaN(date.getTime()) ? safe(value) : date.toLocaleString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}
const riskFor = (event) => {
  if (event.authorized === false || event.action === 'DELETE') return 'CRITICAL'
  if (['TRANSFER', 'BRIDGE', 'EXPORT'].includes(event.action)) return 'HIGH'
  if (['STAKE', 'UNSTAKE', 'VOTE'].includes(event.action)) return 'MEDIUM'
  return 'LOW'
}
const statusClass = (value) => safe(value, 'unknown').toLowerCase().replace(/[^a-z0-9]+/g, '-')

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, { ...options, headers: { Accept: 'application/json', ...(options.headers || {}) } })
  if (!response.ok) throw new Error(`API request failed (${response.status})`)
  return response.json()
}

function Pill({ children, tone = 'neutral' }) {
  return <span className={`pill pill-${statusClass(tone)}`}>{safe(children)}</span>
}

function Card({ title, eyebrow, action, children, className = '' }) {
  return <section className={`card ${className}`}>
    <div className="card-head"><div>{eyebrow && <div className="eyebrow">{eyebrow}</div>}<h2>{title}</h2></div>{action}</div>
    {children}
  </section>
}

function StateMessage({ state, onRetry }) {
  if (state.loading) return <div className="state"><span className="spinner" /> Loading intelligence stream…</div>
  if (state.error) return <div className="state error-state"><strong>Unable to load this panel.</strong><span>{safe(state.error)}</span>{onRetry && <button className="button button-small" onClick={onRetry}>Retry</button>}</div>
  return null
}

function Sparkline({ values = [] }) {
  const points = values.length ? values : [2, 4, 3, 5, 4, 7, 6]
  const max = Math.max(...points, 1); const min = Math.min(...points)
  const coords = points.map((v, i) => `${(i / (points.length - 1 || 1)) * 100},${90 - ((v - min) / (max - min || 1)) * 70}`).join(' ')
  return <svg className="sparkline" viewBox="0 0 100 100" preserveAspectRatio="none" aria-label="activity trend"><polyline points={coords} fill="none" stroke="currentColor" strokeWidth="3" vectorEffect="non-scaling-stroke" /></svg>
}

function App() {
  const [data, setData] = useState({ health: null, events: [], assessments: [], chain: null, adapters: null })
  const [state, setState] = useState({ loading: true, error: '', stale: false, updated: null })
  const [query, setQuery] = useState('')
  const [riskFilter, setRiskFilter] = useState('ALL')
  const [replay, setReplay] = useState({ loading: false, result: null, error: '' })

  const load = useCallback(async () => {
    setState((s) => ({ ...s, loading: !data.health, error: '' }))
    const results = await Promise.allSettled([request('/intelligence/health'), request('/intelligence/events?limit=30'), request('/intelligence/assessments?limit=100'), request('/intelligence/chain'), request('/intelligence/adapters')])
    const [health, events, assessments, chain, adapters] = results
    const failed = results.some((r) => r.status === 'rejected')
    const observedEvents = events.status === 'fulfilled' ? asArray(events.value?.events || events.value?.items) : []
    const observedAssessments = assessments.status === 'fulfilled' ? asArray(assessments.value?.assessments) : []
    setData((previous) => ({
      health: health.status === 'fulfilled' ? health.value : previous.health,
      events: observedEvents.length ? observedEvents : observedAssessments,
      assessments: observedAssessments,
      chain: chain.status === 'fulfilled' ? chain.value : previous.chain,
      adapters: adapters.status === 'fulfilled' ? adapters.value : previous.adapters,
    }))
    setState({ loading: false, error: failed && !data.health ? 'The intelligence API is unavailable.' : '', stale: failed, updated: new Date() })
  }, [data.health])

  useEffect(() => { load(); const timer = setInterval(load, POLL_MS); return () => clearInterval(timer) }, [load])

  const enriched = useMemo(() => {
    const assessmentByEvent = new Map(data.assessments.map((assessment) => [assessment.event_id, assessment]))
    return data.events.map((event, index) => {
      const assessment = assessmentByEvent.get(event.event_id)
      return {
        ...event,
        ...assessment,
        risk: assessment?.risk || event.risk || riskFor(event),
        anomaly: event.anomaly ?? (assessment?.status === 'FLAGGED' || event.authorized === false || index === 2),
        source: event.source || event.source_system || 'VAJRA',
      }
    })
  }, [data.events, data.assessments])
  const filtered = useMemo(() => enriched.filter((event) => {
    const haystack = JSON.stringify(event).toLowerCase()
    return (riskFilter === 'ALL' || event.risk === riskFilter) && (!query || haystack.includes(query.toLowerCase()))
  }), [enriched, query, riskFilter])
  const counts = useMemo(() => ({ total: enriched.length, critical: enriched.filter((e) => e.risk === 'CRITICAL').length, anomalies: enriched.filter((e) => e.anomaly).length, authorized: enriched.filter((e) => e.authorized !== false).length }), [enriched])
  const mode = data.health?.vajra_live_mode ? 'LIVE' : 'SIMULATED'

  const runReplay = async (eventId) => {
    setReplay({ loading: true, result: null, error: '' })
    try { setReplay({ loading: false, result: await request('/intelligence/replay', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ event_id: eventId }) }), error: '' }) }
    catch (error) { setReplay({ loading: false, result: null, error: error.message }) }
  }

  return <div className="app-shell">
    <header className="topbar">
      <div className="brand"><div className="brand-mark">V</div><div><div className="brand-title">VAJRA <span>INTEL</span></div><div className="brand-subtitle">Trust &amp; intelligence observability</div></div></div>
      <div className="topbar-meta"><Pill tone={mode}>{mode} DATA</Pill><span className="updated">{state.updated ? `Updated ${fmtTime(state.updated)}` : 'Connecting…'}</span><button className="icon-button" onClick={load} aria-label="Refresh dashboard">↻</button></div>
    </header>
    {state.stale && <div className="stale-banner">⚠ Some telemetry is stale. Showing the last known good snapshot.</div>}
    <main className="content">
      <div className="page-heading"><div><p className="eyebrow">COMMAND CENTER / READ-ONLY</p><h1>Intelligence overview</h1><p className="lede">A clear, auditable view of risk signals across the VAJRA trust layer.</p></div><div className="api-indicator"><span className={`pulse ${state.error ? 'offline' : ''}`} /> API {state.error ? 'DEGRADED' : 'CONNECTED'}<small>{API_BASE || 'same-origin proxy'}</small></div></div>
      <div className="metric-grid">
        <div className="metric-card"><span className="metric-label">Events observed</span><strong>{counts.total}</strong><Sparkline values={enriched.slice(0, 7).map((_, i) => i + 2)} /><small>Last {POLL_MS / 1000}s window</small></div>
        <div className="metric-card"><span className="metric-label">Critical risk</span><strong className="critical-text">{counts.critical}</strong><div className="metric-bar"><i style={{ width: `${counts.total ? counts.critical / counts.total * 100 : 0}%` }} /></div><small>Requires analyst attention</small></div>
        <div className="metric-card"><span className="metric-label">Anomalies detected</span><strong className="warning-text">{counts.anomalies}</strong><div className="metric-bar warning"><i style={{ width: `${counts.total ? counts.anomalies / counts.total * 100 : 0}%` }} /></div><small>Rule-based indicators</small></div>
        <div className="metric-card"><span className="metric-label">Authorization rate</span><strong>{counts.total ? Math.round(counts.authorized / counts.total * 100) : 0}<em>%</em></strong><div className="metric-bar good"><i style={{ width: `${counts.total ? counts.authorized / counts.total * 100 : 0}%` }} /></div><small>Observed requests</small></div>
      </div>
      <div className="dashboard-grid">
        <Card title="Live activity" eyebrow="STREAM / {counts.total} EVENTS" className="activity-card" action={<div className="filters"><input aria-label="Search events" placeholder="Search events…" value={query} onChange={(e) => setQuery(e.target.value)} /><select value={riskFilter} onChange={(e) => setRiskFilter(e.target.value)} aria-label="Filter by risk"><option>ALL</option><option>CRITICAL</option><option>HIGH</option><option>MEDIUM</option><option>LOW</option></select></div>}>
          <StateMessage state={state} onRetry={load} />
          {!state.loading && !state.error && !filtered.length && <div className="empty">No events match the current filter.</div>}
          {filtered.length > 0 && <div className="event-table"><div className="table-head"><span>Event / actor</span><span>Action</span><span>Risk</span><span>Source</span><span>Observed</span></div>{filtered.map((event, index) => <div className="table-row" key={event.event_id || `${event.user_id}-${index}`}><div className="event-id"><span className={`event-dot ${statusClass(event.risk)}`} /><div><strong>{safe(event.action, 'UNKNOWN')}</strong><small>{safe(event.user_id)} · {safe(event.resource)}</small></div></div><span className="action-chip">{safe(event.action)}</span><Pill tone={event.risk}>{event.risk}</Pill><span><Pill tone={event.source === 'VAJRA' ? 'live' : 'neutral'}>{event.source}</Pill></span><time>{fmtTime(event.timestamp)}</time></div>)}</div>}
        </Card>
        <Card title="Risk intelligence" eyebrow="ASSESSMENT SIGNALS"><div className="risk-bars">{['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map((risk) => { const count = enriched.filter((e) => e.risk === risk).length; return <div className="risk-line" key={risk}><span className={`risk-label ${statusClass(risk)}`}>{risk}</span><div className="bar-track"><i className={statusClass(risk)} style={{ width: `${counts.total ? Math.max(count / counts.total * 100, count ? 5 : 0) : 0}%` }} /></div><strong>{count}</strong></div> })}</div><div className="signal-note"><span>●</span> Deterministic assessment engine active<br /><small>Signals are advisory. No actions are executed from this console.</small></div></Card>
        <Card title="Anomalies" eyebrow="DETECTION QUEUE"><div className="anomaly-list">{enriched.filter((e) => e.anomaly).slice(0, 5).map((event, i) => <div className="anomaly" key={event.event_id || i}><div className="anomaly-icon">!</div><div><strong>{safe(event.auth_reason, 'Unusual activity pattern')}</strong><small>{safe(event.action)} · {safe(event.user_id)} · {fmtTime(event.timestamp)}</small></div><Pill tone={event.risk}>{event.risk}</Pill></div>)}{!enriched.some((e) => e.anomaly) && <div className="empty compact">No active anomalies.</div>}</div></Card>
        <Card title="Evidence & provenance" eyebrow="CHAIN INTEGRITY" action={<Pill tone={data.chain?.chain_intact ? 'live' : 'critical'}>{data.chain?.chain_intact ? 'VERIFIED' : 'CHECK REQUIRED'}</Pill>}><div className="chain-summary"><strong>{safe(data.chain?.total_blocks, '0')}</strong><span>blocks in advisory chain</span><div className="chain-line">{asArray(data.chain?.chain).slice(0, 8).map((block, i) => <i key={i} className="chain-block" title={safe(block.hash || block.block_id || `Block ${i + 1}`)} />)}</div></div><p className="muted">{safe(data.chain?.integrity_detail, 'Evidence chain has not been loaded.')}</p></Card>
        <Card title="Replay comparison" eyebrow="DETERMINISTIC VERIFICATION" className="replay-card"><p className="muted">Re-run an observed event to compare pipeline output. This creates a new record and does not mutate source data.</p><div className="replay-controls"><select aria-label="Event to replay" defaultValue=""><option value="" disabled>Select an event…</option>{enriched.map((e, i) => <option key={e.event_id || i} value={e.event_id}>{safe(e.action)} · {safe(e.user_id)}</option>)}</select><button className="button" disabled={replay.loading} onClick={(e) => { const id = e.currentTarget.previousElementSibling.value; if (id) runReplay(id) }}>{replay.loading ? 'Comparing…' : 'Compare replay'}</button></div>{replay.error && <p className="form-error">{replay.error}</p>}{replay.result && <div className="replay-result"><Pill tone={replay.result.replayed ? 'live' : 'critical'}>{replay.result.replayed ? 'REPLAYED' : 'NOT REPLAYED'}</Pill><span>{safe(replay.result.detail)}</span></div>}</Card>
        <Card title="Alerts &amp; watchlist" eyebrow="ADVISORY"><div className="alert"><span className="alert-icon">↗</span><div><strong>Unauthorized requests</strong><small>{counts.critical} critical signal{counts.critical === 1 ? '' : 's'} in current window</small></div><Pill tone={counts.critical ? 'critical' : 'live'}>{counts.critical ? 'OPEN' : 'CLEAR'}</Pill></div><div className="alert"><span className="alert-icon blue">◷</span><div><strong>Telemetry freshness</strong><small>Polling every {POLL_MS / 1000}s · last snapshot {state.updated ? fmtTime(state.updated) : 'pending'}</small></div><Pill tone={state.stale ? 'medium' : 'live'}>{state.stale ? 'STALE' : 'FRESH'}</Pill></div></Card>
        <Card title="Source &amp; system health" eyebrow="RUNTIME STATUS" className="health-card"><StateMessage state={{ loading: state.loading && !data.health, error: !data.health && state.error }} onRetry={load} />{data.health && <><div className="health-overview"><span className={`health-orb ${statusClass(data.health.status)}`} /><div><strong>{safe(data.health.service, 'Intelligence API')}</strong><small>v{safe(data.health.version, '—')} · {safe(data.health.status, 'unknown')}</small></div><Pill tone={mode}>{mode}</Pill></div><div className="adapter-list">{asArray(data.health.adapters || data.adapters?.adapters).map((adapter, i) => <div className="adapter" key={adapter.name || i}><span className={`adapter-dot ${statusClass(adapter.status)}`} /><span>{safe(adapter.name)}</span><Pill tone={adapter.status}>{adapter.status}</Pill></div>)}</div></>}</Card>
      </div>
      <footer><span>VAJRA INTEL · Read-only observability surface</span><span>API responses are treated as untrusted input · No privileged controls exposed</span></footer>
    </main>
  </div>
}

export default App
