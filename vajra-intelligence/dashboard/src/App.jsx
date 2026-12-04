import { useCallback, useEffect, useMemo, useRef, useState } from 'react'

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

function App() {
  const [data, setData] = useState({ health: null, events: [], eventsMode: 'UNKNOWN', assessments: [], chain: null, adapters: null, readiness: null, alerts: [], incidents: null, dependencies: null, governance: null })
  const [state, setState] = useState({ loading: true, error: '', stale: false, updated: null, apiStatus: 'checking' })
  const hasSnapshot = useRef(false)
  const [query, setQuery] = useState('')
  const [riskFilter, setRiskFilter] = useState('ALL')
  const [replay, setReplay] = useState({ loading: false, result: null, error: '' })
  const [selectedEventId, setSelectedEventId] = useState('')

  const load = useCallback(async () => {
    setState((s) => ({ ...s, loading: !hasSnapshot.current, error: '' }))
    const results = await Promise.allSettled([request('/intelligence/health'), request('/intelligence/events?limit=30'), request('/intelligence/assessments?limit=100'), request('/intelligence/chain'), request('/intelligence/adapters'), request('/intelligence/readiness'), request('/intelligence/alerts?limit=50'), request('/intelligence/incidents?limit=50'), request('/intelligence/dependencies'), request('/intelligence/governance/status')])
    const [health, events, assessments, chain, adapters, readiness, alerts, incidents, dependencies, governance] = results
    const failed = results.some((r) => r.status === 'rejected')
    const observedEvents = events.status === 'fulfilled' ? asArray(events.value?.events || events.value?.items) : []
    const observedAssessments = assessments.status === 'fulfilled' ? asArray(assessments.value?.assessments) : []
    const observedAlerts = alerts.status === 'fulfilled' ? asArray(alerts.value?.alerts) : []
    const observedEventMode = events.status === 'fulfilled' ? events.value?._status || 'UNKNOWN' : 'ERROR'
    const eventsSnapshotValid = events.status === 'fulfilled' && ['LIVE', 'SIMULATED'].includes(observedEventMode)
    if (results.some((result) => result.status === 'fulfilled')) hasSnapshot.current = true
    setData((previous) => {
      const localFallback = !previous.events.length && observedAssessments.length > 0
      return {
        health: health.status === 'fulfilled' ? health.value : previous.health,
        events: eventsSnapshotValid
          ? observedEvents
          : previous.events.length
            ? previous.events
            : localFallback
              ? observedAssessments
              : previous.events,
        eventsMode: eventsSnapshotValid
          ? observedEventMode
          : previous.events.length
            ? previous.eventsMode
            : localFallback
              ? 'LOCAL'
              : observedEventMode,
        assessments: assessments.status === 'fulfilled' ? observedAssessments : previous.assessments,
        chain: chain.status === 'fulfilled' ? chain.value : previous.chain,
        adapters: adapters.status === 'fulfilled' ? adapters.value : previous.adapters,
        readiness: readiness.status === 'fulfilled' ? readiness.value : previous.readiness,
        alerts: alerts.status === 'fulfilled' ? observedAlerts : previous.alerts,
        incidents: incidents.status === 'fulfilled' ? incidents.value : previous.incidents,
        dependencies: dependencies.status === 'fulfilled' ? dependencies.value : previous.dependencies,
        governance: governance.status === 'fulfilled' ? governance.value : previous.governance,
      }
    })
    setState((previous) => ({
      loading: false,
      error: failed && !hasSnapshot.current
        ? 'The intelligence API is unavailable.'
        : '',
      stale: failed || (health.status === 'fulfilled' && health.value.status !== 'ok') || observedEventMode === 'ERROR',
      updated: results.some((result) => result.status === 'fulfilled') ? new Date() : previous.updated,
      apiStatus: health.status === 'fulfilled' ? health.value.status : 'unavailable',
    }))
  }, [])

  useEffect(() => { load(); const timer = setInterval(load, POLL_MS); return () => clearInterval(timer) }, [load])

  const enriched = useMemo(() => {
    const assessmentByEvent = new Map(data.assessments.map((assessment) => [assessment.event_id, assessment]))
    return data.events.map((event) => {
      const assessment = assessmentByEvent.get(event.event_id)
      return {
        ...event,
        event_reason: event.reason,
        assessment: assessment || null,
        ...assessment,
        risk: assessment?.risk || event.risk || 'NOT ASSESSED',
        anomaly: event.anomaly ?? (assessment?.status === 'FLAGGED' || event.authorized === false),
        source: event.source || event.source_system || 'UNKNOWN',
      }
    })
  }, [data.events, data.assessments])
  const filtered = useMemo(() => enriched.filter((event) => {
    const haystack = JSON.stringify(event).toLowerCase()
    return (riskFilter === 'ALL' || event.risk === riskFilter) && (!query || haystack.includes(query.toLowerCase()))
  }), [enriched, query, riskFilter])
  const counts = useMemo(() => ({
    total: enriched.length,
    critical: enriched.filter((e) => e.risk === 'CRITICAL').length,
    anomalies: enriched.filter((e) => e.anomaly).length,
    assessed: enriched.filter((e) => e.risk !== 'NOT ASSESSED').length,
  }), [enriched])
  const mode = data.eventsMode
  const inspectable = useMemo(() => {
    const eventIds = new Set(enriched.map((event) => event.event_id))
    const localAssessments = data.assessments
      .filter((assessment) => !eventIds.has(assessment.event_id))
      .map((assessment) => ({
        ...assessment,
        action: 'LOCAL ASSESSMENT',
        event_reason: '',
        assessment,
        source: 'LOCAL',
      }))
    return [...enriched, ...localAssessments]
  }, [enriched, data.assessments])
  const selectedEvent = inspectable.find((event) => event.event_id === selectedEventId) || inspectable[0]
  const selectedEvidence = selectedEvent
    ? asArray(data.chain?.chain).find((record) => record.event_id === selectedEvent.event_id)
    : null

  const runReplay = async (eventId) => {
    setReplay({ loading: true, result: null, error: '' })
    try { setReplay({ loading: false, result: await request('/intelligence/replay', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ event_id: eventId }) }), error: '' }) }
    catch (error) { setReplay({ loading: false, result: null, error: error.message }) }
  }

  return <div className="app-shell">
    <header className="topbar">
      <div className="brand"><div className="brand-mark">V</div><div><div className="brand-title">VAJRA <span>INTEL</span></div><div className="brand-subtitle">Trust &amp; intelligence observability</div></div></div>
      <div className="topbar-meta"><Pill tone={mode}>EVENTS: {mode}</Pill><span className="updated">{state.updated ? `Updated ${fmtTime(state.updated)}` : 'Connecting…'}</span><button className="icon-button" onClick={load} aria-label="Refresh dashboard">↻</button></div>
    </header>
    {state.stale && <div className="stale-banner">⚠ Some telemetry is stale. Showing the last known good snapshot.</div>}
    <main className="content">
      <div className="page-heading"><div><p className="eyebrow">COMMAND CENTER / READ-ONLY</p><h1>Intelligence overview</h1><p className="lede">A clear, auditable view of risk signals across the VAJRA trust layer.</p></div><div className="api-indicator"><span className={`pulse ${state.apiStatus !== 'ok' ? 'offline' : ''}`} /> API {safe(state.apiStatus, 'unavailable').toUpperCase()}<small>{API_BASE || 'same-origin proxy'}</small></div></div>
      <div className="metric-grid">
        <div className="metric-card"><span className="metric-label">Events in snapshot</span><strong>{counts.total}</strong><small>Source: {mode}</small></div>
        <div className="metric-card"><span className="metric-label">Critical risk</span><strong className="critical-text">{counts.critical}</strong><div className="metric-bar"><i style={{ width: `${counts.total ? counts.critical / counts.total * 100 : 0}%` }} /></div><small>Requires analyst attention</small></div>
        <div className="metric-card"><span className="metric-label">Anomalies detected</span><strong className="warning-text">{counts.anomalies}</strong><div className="metric-bar warning"><i style={{ width: `${counts.total ? counts.anomalies / counts.total * 100 : 0}%` }} /></div><small>Rule-based indicators</small></div>
        <div className="metric-card"><span className="metric-label">Events assessed</span><strong>{counts.assessed}</strong><div className="metric-bar good"><i style={{ width: `${counts.total ? counts.assessed / counts.total * 100 : 0}%` }} /></div><small>Of {counts.total} displayed events</small></div>
      </div>
      <div className="dashboard-grid">
        <Card title="Event activity" eyebrow={`SOURCE: ${mode} / ${counts.total} EVENTS`} className="activity-card" action={<div className="filters"><input aria-label="Search events" placeholder="Search events…" value={query} onChange={(e) => setQuery(e.target.value)} /><select value={riskFilter} onChange={(e) => setRiskFilter(e.target.value)} aria-label="Filter by risk"><option>ALL</option><option>CRITICAL</option><option>HIGH</option><option>MEDIUM</option><option>LOW</option><option>NOT ASSESSED</option></select></div>}>
          <StateMessage state={state} onRetry={load} />
          {!state.loading && !state.error && !filtered.length && <div className="empty">No events match the current filter.</div>}
          {filtered.length > 0 && <div className="event-table"><div className="table-head"><span>Event / actor</span><span>Action</span><span>Risk</span><span>Source</span><span>Observed</span></div>{filtered.map((event, index) => <div className="table-row" key={event.event_id || `${event.user_id}-${index}`}><div className="event-id"><span className={`event-dot ${statusClass(event.risk)}`} /><div><strong>{safe(event.action, 'UNKNOWN')}</strong><small>{safe(event.user_id)} · {safe(event.resource)}</small></div></div><span className="action-chip">{safe(event.action)}</span><Pill tone={event.risk}>{event.risk}</Pill><span><Pill tone={mode === 'LIVE' ? 'live' : 'neutral'}>{mode === 'LIVE' ? event.source : `${event.source} · ${mode}`}</Pill></span><time>{fmtTime(event.timestamp)}</time></div>)}</div>}
        </Card>
        <Card title="Risk intelligence" eyebrow="ASSESSMENT SIGNALS"><div className="risk-bars">{['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map((risk) => { const count = enriched.filter((e) => e.risk === risk).length; return <div className="risk-line" key={risk}><span className={`risk-label ${statusClass(risk)}`}>{risk}</span><div className="bar-track"><i className={statusClass(risk)} style={{ width: `${counts.total ? Math.max(count / counts.total * 100, count ? 5 : 0) : 0}%` }} /></div><strong>{count}</strong></div> })}</div><div className="signal-note"><span>●</span> Deterministic assessment engine active<br /><small>Signals are advisory. No actions are executed from this console.</small></div></Card>
        <Card title="Anomalies" eyebrow="DETECTION QUEUE"><div className="anomaly-list">{enriched.filter((e) => e.anomaly).slice(0, 5).map((event, i) => <div className="anomaly" key={event.event_id || i}><div className="anomaly-icon">!</div><div><strong>{safe(event.auth_reason, 'Unusual activity pattern')}</strong><small>{safe(event.action)} · {safe(event.user_id)} · {fmtTime(event.timestamp)}</small></div><Pill tone={event.risk}>{event.risk}</Pill></div>)}{!enriched.some((e) => e.anomaly) && <div className="empty compact">No active anomalies.</div>}</div></Card>
        <Card title="Evidence & provenance" eyebrow="CHAIN INTEGRITY" action={<Pill tone={data.chain?.chain_intact ? 'live' : 'critical'}>{data.chain?.chain_intact ? 'VERIFIED' : 'CHECK REQUIRED'}</Pill>}><div className="chain-summary"><strong>{safe(data.chain?.total_blocks, '0')}</strong><span>blocks in advisory chain</span><div className="chain-line">{asArray(data.chain?.chain).slice(0, 8).map((block, i) => <i key={i} className="chain-block" title={safe(block.hash || block.block_id || `Block ${i + 1}`)} />)}</div></div><p className="muted">{safe(data.chain?.integrity_detail, 'Evidence chain has not been loaded.')}</p></Card>
        <Card title="Replay comparison" eyebrow="DETERMINISTIC VERIFICATION" className="replay-card"><p className="muted">Re-run an observed event to compare pipeline output. This creates a new record and does not mutate source data.</p><div className="replay-controls"><select aria-label="Event to replay" defaultValue=""><option value="" disabled>Select an event…</option>{enriched.map((e, i) => <option key={e.event_id || i} value={e.event_id}>{safe(e.action)} · {safe(e.user_id)}</option>)}</select><button className="button" disabled={replay.loading} onClick={(e) => { const id = e.currentTarget.previousElementSibling.value; if (id) runReplay(id) }}>{replay.loading ? 'Comparing…' : 'Compare replay'}</button></div>{replay.error && <p className="form-error">{replay.error}</p>}{replay.result && <div className="replay-result"><Pill tone={replay.result.replayed ? 'live' : 'critical'}>{replay.result.replayed ? 'REPLAYED' : 'NOT REPLAYED'}</Pill><span>{safe(replay.result.detail)}</span></div>}</Card>
        <Card title="Advisory alerts" eyebrow={`LOCAL / ${data.alerts.length} RECORDS`}><div className="anomaly-list">{data.alerts.slice(0, 8).map((alert) => <div className="alert" key={alert.alert_id}><span className="alert-icon">!</span><div><strong>{safe(alert.message)}</strong><small>{safe(alert.alert_type)} · {safe(alert.event_id, 'No event ID')} · {fmtTime(alert.created_at)}</small></div><Pill tone={alert.severity}>{alert.severity}</Pill></div>)}{!data.alerts.length && <div className="empty compact">No persisted advisory alerts.</div>}</div><p className="muted">Alerts are local intelligence records, not TANTRA decisions or enforcement results.</p></Card>
        <Card title="Source &amp; system health" eyebrow="RUNTIME STATUS" className="health-card"><StateMessage state={{ loading: state.loading && !data.health, error: !data.health && state.error }} onRetry={load} />{data.health && <><div className="health-overview"><span className={`health-orb ${statusClass(data.health.status)}`} /><div><strong>{safe(data.health.service, 'Intelligence API')}</strong><small>v{safe(data.health.version, '—')} · {safe(data.health.status, 'unknown')}</small></div><Pill tone={mode}>{mode}</Pill></div><div className="adapter-list">{asArray(data.health.adapters || data.adapters?.adapters).map((adapter, i) => <div className="adapter" key={adapter.name || i}><span className={`adapter-dot ${statusClass(adapter.status)}`} /><div><span>{safe(adapter.name)}</span><small>{adapter.observed ? 'Observed health check' : safe(adapter.detail, 'Configured status only')}</small></div><Pill tone={adapter.status}>{adapter.status}</Pill></div>)}</div></>}</Card>
        <Card title="BIQOS readiness" eyebrow="TRUTH BOARD" className="readiness-card"><div className="readiness-list">{asArray(data.readiness?.statuses).map((item, i) => <div className="readiness-item" key={item.requirement || i}><div><strong>{safe(item.requirement)}</strong><small>{safe(item.reason)}</small><small>Evidence: {safe(item.evidence)}</small></div><Pill tone={item.status}>{item.status}</Pill></div>)}</div>{!data.readiness && <div className="empty compact">Readiness data unavailable.</div>}</Card>
        <Card title="Cybersecurity incidents" eyebrow={`CORRELATED / ${asArray(data.incidents?.incidents).length} RECORDS`} className="incident-card"><div className="incident-summary"><span><strong>{safe(data.incidents?.summary?.open, '0')}</strong> open</span><span><strong>{safe(data.incidents?.summary?.high_or_critical, '0')}</strong> high/critical</span><span><strong>{safe(data.incidents?.summary?.duplicates_suppressed, '0')}</strong> duplicates suppressed</span></div><div className="anomaly-list">{asArray(data.incidents?.incidents).slice(0, 6).map((incident) => <div className="anomaly" key={incident.incident_id}><span className={`adapter-dot ${statusClass(incident.severity)}`} /><div><strong>{safe(incident.rationale)}</strong><small>{safe(incident.event_count)} event(s) · {safe(incident.proposed_action)} · TANTRA {incident.tantra_required ? 'required' : 'not required'}</small></div><Pill tone={incident.severity}>{incident.severity}</Pill></div>)}{!asArray(data.incidents?.incidents).length && <div className="empty compact">No correlated incidents. Correlation is advisory; no enforcement is executed.</div>}</div></Card>
        <Card title="Integration dependency map" eyebrow="HONEST CONNECTION STATES" className="dependency-card"><div className="adapter-list">{asArray(data.dependencies?.services).map((service) => <div className="adapter" key={service.name}><span className={`adapter-dot ${statusClass(service.status)}`} /><div><span>{safe(service.name)}{service.governed ? ' · governed' : ''}</span><small>{safe(service.endpoint)}</small><small>{safe(service.detail)}</small></div><Pill tone={service.status}>{service.status}</Pill></div>)}{!data.dependencies && <div className="empty compact">Dependency map unavailable.</div>}</div><p className="muted">BLOCKED = no approved contract configured. SIMULATED = no read-only endpoint configured. Neither state is reported as LIVE.</p></Card>
        <Card title="Governed integration" eyebrow="TANTRA / PERMISSIONS / RECOVERY" className="governance-card"><div className="readiness-list">{[['TANTRA', data.governance?.tantra], ['Permissions', data.governance?.permissions], ['Recovery', data.governance?.recovery]].map(([label, item]) => <div className="readiness-item" key={label}><div><strong>{label}</strong><small>{safe(item?.endpoint || 'NOT CONFIGURED')}</small></div><Pill tone={item?.configured ? 'configured' : 'blocked'}>{item?.configured ? 'CONFIGURED' : 'BLOCKED'}</Pill></div>)}</div><p className="muted">This console can request a governed decision but never executes enforcement or submits a transaction.</p></Card>
        <Card title="Event and evidence details" eyebrow="EVENT / ASSESSMENT INSPECTOR" className="trace-card" action={<select value={selectedEvent?.event_id || ''} onChange={(event) => setSelectedEventId(event.target.value)} aria-label="Select event to inspect"><option value="" disabled>Select an event…</option>{inspectable.map((event, index) => <option key={event.event_id || index} value={event.event_id}>{safe(event.action)} · {safe(event.event_id)}</option>)}</select>}>{selectedEvent ? <dl className="trace-details"><dt>Event ID</dt><dd>{safe(selectedEvent.event_id, 'NOT AVAILABLE')}</dd><dt>Trace ID</dt><dd>{safe(selectedEvent.assessment?.trace_id, 'NOT ASSESSED')}</dd><dt>Assessment model</dt><dd>{safe(selectedEvent.assessment?.model_id, 'NOT ASSESSED')}</dd><dt>Confidence</dt><dd>{typeof selectedEvent.assessment?.confidence === 'number' ? `${Math.round(selectedEvent.assessment.confidence * 100)}%` : 'NOT ASSESSED'}</dd><dt>Assessment rationale</dt><dd>{safe(selectedEvent.assessment?.reason, 'NOT ASSESSED')}</dd><dt>Event context</dt><dd>{safe(selectedEvent.event_reason || selectedEvent.auth_reason, 'NOT PROVIDED')}</dd><dt>Local evidence</dt><dd>{selectedEvidence ? `Block ${selectedEvidence.block_id} · ${selectedEvidence.tx_ref}` : 'NOT AVAILABLE'}</dd><dt>Evidence boundary</dt><dd>Local advisory SQLite only; not authoritative VAJRA evidence.</dd></dl> : <div className="empty compact">No event or assessment is available to inspect.</div>}</Card>
      </div>
      <footer><span>VAJRA INTEL · Read-only observability surface</span><span>API responses are treated as untrusted input · No privileged controls exposed</span></footer>
    </main>
  </div>
}

export default App
