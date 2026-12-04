"""
intelligence/correlation.py — Security event correlation and incident records.

This module converts individual synthetic/observed security events into
correlated incident records. It is deliberately deterministic and local:

- It does not execute enforcement.
- It does not call TANTRA.
- It records the exact event IDs, trace IDs and evidence gaps that a later
  governed workflow must consume.

Correlation rule (deterministic, explainable):
    key = actor + resource
    An event joins the most recent OPEN incident for the same key when the
    incident was last seen inside CORRELATION_WINDOW_SECONDS. Duplicate
    event_ids never create a second incident.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from config import settings

_SEVERITY_WEIGHT = {"LOW": 10, "MEDIUM": 30, "HIGH": 60, "CRITICAL": 90}
_SEVERITY_ORDER = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
_TANTRA_ACTIONS = {"DELETE", "EXPORT", "TRANSFER", "BRIDGE", "STAKE", "UNSTAKE", "VOTE"}
_LOCK = threading.Lock()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class SecurityEvent(BaseModel):
    """Normalised security signal accepted by the correlation engine."""

    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    actor: str = Field(..., description="User, wallet, or service that produced the signal.")
    action: str = Field(..., description="Normalised action verb.")
    resource: str = Field(..., description="Target resource or contract.")
    severity: str = Field(default="MEDIUM", description="LOW | MEDIUM | HIGH | CRITICAL")
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    timestamp: str = Field(default_factory=_now_iso, description="ISO 8601 UTC event time.")
    trace_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    source_system: str = Field(default="VAJRA")
    evidence_ref: str = Field(default="", description="Authoritative evidence reference, if any.")
    rationale: str = Field(default="", description="Why this signal was raised.")
    proposed_action: str = Field(default="REVIEW")
    metadata: dict[str, Any] = Field(default_factory=dict)


class Incident(BaseModel):
    """Correlated incident — a reviewable bundle, never an enforcement result."""

    incident_id: str
    correlation_key: str
    status: str = "OPEN"
    severity: str
    risk_score: int
    event_count: int
    duplicate_count: int = 0
    event_ids: list[str]
    trace_ids: list[str]
    actors: list[str]
    resources: list[str]
    rationale: str
    evidence_gaps: list[str]
    proposed_action: str
    tantra_required: bool
    created_at: str
    updated_at: str


# ── Persistence ───────────────────────────────────────────────────────────────

def _connect() -> sqlite3.Connection:
    path = Path(settings.INCIDENT_DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create incident tables. Safe to call repeatedly."""
    with _LOCK, _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS incidents (
                incident_id      TEXT PRIMARY KEY,
                correlation_key  TEXT NOT NULL,
                status           TEXT NOT NULL,
                severity         TEXT NOT NULL,
                risk_score       INTEGER NOT NULL,
                event_count      INTEGER NOT NULL,
                duplicate_count  INTEGER NOT NULL DEFAULT 0,
                event_ids        TEXT NOT NULL,
                trace_ids        TEXT NOT NULL,
                actors           TEXT NOT NULL,
                resources        TEXT NOT NULL,
                rationale        TEXT NOT NULL,
                evidence_gaps    TEXT NOT NULL,
                proposed_action  TEXT NOT NULL,
                tantra_required  INTEGER NOT NULL,
                created_at       TEXT NOT NULL,
                updated_at       TEXT NOT NULL,
                last_seen_epoch  REAL NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS incident_events (
                event_id    TEXT PRIMARY KEY,
                incident_id TEXT NOT NULL,
                received_at TEXT NOT NULL
            )
            """
        )


def _row_to_incident(row: sqlite3.Row) -> Incident:
    return Incident(
        incident_id=row["incident_id"],
        correlation_key=row["correlation_key"],
        status=row["status"],
        severity=row["severity"],
        risk_score=row["risk_score"],
        event_count=row["event_count"],
        duplicate_count=row["duplicate_count"],
        event_ids=json.loads(row["event_ids"]),
        trace_ids=json.loads(row["trace_ids"]),
        actors=json.loads(row["actors"]),
        resources=json.loads(row["resources"]),
        rationale=row["rationale"],
        evidence_gaps=json.loads(row["evidence_gaps"]),
        proposed_action=row["proposed_action"],
        tantra_required=bool(row["tantra_required"]),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def _correlation_key(event: SecurityEvent) -> str:
    return f"{event.actor.strip().lower()}|{event.resource.strip().lower()}"


def _incident_for_duplicate(conn: sqlite3.Connection, event_id: str) -> Incident | None:
    row = conn.execute(
        "SELECT incident_id FROM incident_events WHERE event_id=?", (event_id,)
    ).fetchone()
    if not row:
        return None
    incident_row = conn.execute(
        "SELECT * FROM incidents WHERE incident_id=?", (row["incident_id"],)
    ).fetchone()
    return _row_to_incident(incident_row) if incident_row else None


def _open_incident(conn: sqlite3.Connection, key: str, now_epoch: float) -> sqlite3.Row | None:
    threshold = now_epoch - settings.CORRELATION_WINDOW_SECONDS
    return conn.execute(
        "SELECT * FROM incidents WHERE correlation_key=? AND status='OPEN' "
        "AND last_seen_epoch>=? ORDER BY last_seen_epoch DESC LIMIT 1",
        (key, threshold),
    ).fetchone()


def _merge_incident(
    conn: sqlite3.Connection, row: sqlite3.Row, event: SecurityEvent, now_epoch: float
) -> Incident:
    event_ids = json.loads(row["event_ids"])
    trace_ids = json.loads(row["trace_ids"])
    actors = json.loads(row["actors"])
    resources = json.loads(row["resources"])
    gaps = json.loads(row["evidence_gaps"])

    if event.event_id not in event_ids:
        event_ids.append(event.event_id)
    if event.trace_id not in trace_ids:
        trace_ids.append(event.trace_id)
    if event.actor not in actors:
        actors.append(event.actor)
    if event.resource not in resources:
        resources.append(event.resource)

    severity = max(
        [row["severity"], event.severity.upper()],
        key=lambda value: _SEVERITY_ORDER.index(value) if value in _SEVERITY_ORDER else 0,
    )
    risk_score = min(100, row["risk_score"] + _SEVERITY_WEIGHT.get(event.severity.upper(), 30))
    proposed = "DENY" if severity in {"HIGH", "CRITICAL"} else "REVIEW"
    gaps = _evidence_gaps(event, gaps)

    conn.execute(
        """
        UPDATE incidents SET severity=?, risk_score=?, event_count=?, event_ids=?,
            trace_ids=?, actors=?, resources=?, rationale=?, evidence_gaps=?,
            proposed_action=?, tantra_required=?, updated_at=?, last_seen_epoch=?
        WHERE incident_id=?
        """,
        (
            severity, risk_score, len(event_ids), json.dumps(event_ids),
            json.dumps(trace_ids), json.dumps(actors), json.dumps(resources),
            _rationale(actors, resources, len(event_ids), severity),
            json.dumps(gaps), proposed,
            int(_tantra_required(severity, event.action)), _now_iso(), now_epoch,
            row["incident_id"],
        ),
    )
    conn.execute(
        "INSERT OR IGNORE INTO incident_events(event_id, incident_id, received_at) VALUES (?,?,?)",
        (event.event_id, row["incident_id"], _now_iso()),
    )
    merged = conn.execute(
        "SELECT * FROM incidents WHERE incident_id=?", (row["incident_id"],)
    ).fetchone()
    return _row_to_incident(merged)


def _evidence_gaps(event: SecurityEvent, existing: list[str]) -> list[str]:
    gaps = list(existing)
    if not event.evidence_ref and "No authoritative evidence reference supplied" not in gaps:
        gaps.append("No authoritative evidence reference supplied")
    if not event.rationale and "Source event has no rationale" not in gaps:
        gaps.append("Source event has no rationale")
    return gaps


def _rationale(actors: list[str], resources: list[str], count: int, severity: str) -> str:
    return (
        f"{count} correlated event(s) for actor(s) {', '.join(actors)} "
        f"on resource(s) {', '.join(resources)}; max severity {severity}."
    )


def _tantra_required(severity: str, action: str) -> bool:
    return severity in {"HIGH", "CRITICAL"} or action.upper() in _TANTRA_ACTIONS


def ingest(event: SecurityEvent) -> Incident:
    """Ingest one event, deduplicate it, and return its correlated incident."""
    init_db()
    normalized = event.model_copy(update={"severity": event.severity.upper()})
    now_epoch = time.time()
    key = _correlation_key(normalized)

    with _LOCK, _connect() as conn:
        duplicate = _incident_for_duplicate(conn, normalized.event_id)
        if duplicate is not None:
            conn.execute(
                "UPDATE incidents SET duplicate_count=duplicate_count+1, updated_at=? "
                "WHERE incident_id=?",
                (_now_iso(), duplicate.incident_id),
            )
            row = conn.execute(
                "SELECT * FROM incidents WHERE incident_id=?", (duplicate.incident_id,)
            ).fetchone()
            return _row_to_incident(row)

        existing = _open_incident(conn, key, now_epoch)
        if existing is not None:
            return _merge_incident(conn, existing, normalized, now_epoch)

        incident_id = str(uuid.uuid4())
        severity = normalized.severity if normalized.severity in _SEVERITY_ORDER else "MEDIUM"
        gaps = _evidence_gaps(normalized, [])
        created = _now_iso()
        conn.execute(
            """
            INSERT INTO incidents (
                incident_id, correlation_key, status, severity, risk_score,
                event_count, duplicate_count, event_ids, trace_ids, actors,
                resources, rationale, evidence_gaps, proposed_action,
                tantra_required, created_at, updated_at, last_seen_epoch
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                incident_id, key, "OPEN", severity,
                _SEVERITY_WEIGHT.get(severity, 30), 1, 0,
                json.dumps([normalized.event_id]), json.dumps([normalized.trace_id]),
                json.dumps([normalized.actor]), json.dumps([normalized.resource]),
                _rationale([normalized.actor], [normalized.resource], 1, severity),
                json.dumps(gaps),
                "DENY" if severity in {"HIGH", "CRITICAL"} else "REVIEW",
                int(_tantra_required(severity, normalized.action)), created, created,
                now_epoch,
            ),
        )
        conn.execute(
            "INSERT OR IGNORE INTO incident_events(event_id, incident_id, received_at) VALUES (?,?,?)",
            (normalized.event_id, incident_id, created),
        )
        row = conn.execute(
            "SELECT * FROM incidents WHERE incident_id=?", (incident_id,)
        ).fetchone()
        return _row_to_incident(row)


def list_incidents(limit: int = 100) -> list[Incident]:
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM incidents ORDER BY updated_at DESC LIMIT ?",
            (max(1, min(limit, 1000)),),
        ).fetchall()
        return [_row_to_incident(row) for row in rows]


def get_incident(incident_id: str) -> Incident | None:
    init_db()
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM incidents WHERE incident_id=?", (incident_id,)
        ).fetchone()
        return _row_to_incident(row) if row else None


def summary() -> dict[str, Any]:
    """Small operational summary used by the dependency/readiness views."""
    incidents = list_incidents(1000)
    return {
        "total": len(incidents),
        "open": sum(1 for i in incidents if i.status == "OPEN"),
        "high_or_critical": sum(1 for i in incidents if i.severity in {"HIGH", "CRITICAL"}),
        "duplicates_suppressed": sum(i.duplicate_count for i in incidents),
        "correlation_window_seconds": settings.CORRELATION_WINDOW_SECONDS,
    }
