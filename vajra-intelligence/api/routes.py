"""
api/routes.py — FastAPI routes for the VAJRA Intelligence Layer.

Endpoints:
  POST /intelligence/assess          → Full 6-stage intelligence pipeline
  GET  /intelligence/verify/{id}     → Re-verify evidence chain for event_id
  GET  /intelligence/chain           → Full advisory evidence chain
  GET  /intelligence/health          → Service liveness + adapter status matrix
  GET  /intelligence/adapters        → Adapter capability truth matrix
  POST /intelligence/replay          → Replay pipeline on a past event
  GET  /intelligence/events          → Pull recent events from VAJRA (adapter)
"""
from __future__ import annotations

import json
import logging
import time
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from adapters import (
    ALL_ADAPTERS,
    SOURCE_ADAPTERS,
    vajra_audit_adapter,
    vajra_events_adapter,
    vajra_health_adapter,
)
from api.schemas import (
    AdapterHealthItem,
    AssessRequest,
    AssessResponse,
    ChainResponse,
    GovernanceAuthorizeRequest,
    HealthResponse,
    ReplayRequest,
    ReplayResponse,
    SecurityEventRequest,
    VerifyResponse,
)
from config import RUNTIME_LOGS_DIR, settings
from intelligence.assessment import assess
from intelligence.correlation import (
    SecurityEvent,
    get_incident,
    ingest as ingest_security_event,
    list_incidents,
    summary as incident_summary,
)
from intelligence.decision import decide
from intelligence.evidence import (
    append, get_by_event_id, get_full_chain, init_db, verify_chain, persist_event,
    save_assessment, get_assessment, get_normalized_event, list_alerts, create_alert,
    get_source_cursors, list_assessments,
)
from intelligence.governed import (
    authorize,
    build_dependency_map,
    permission_adapter,
    permissions,
    recovery_adapter,
    recovery_status,
    tantra_adapter,
)
from intelligence.models import IntelligenceEvent, SourceSystem
from intelligence.verification import verify_record
from polling import poll_once

router = APIRouter(prefix="/intelligence", tags=["Intelligence"])
logger = logging.getLogger("vajra.intelligence.api")


# ── Helpers ───────────────────────────────────────────────────────────────────

def _write_replay_log(payload: dict) -> str:
    """Append an ObservableResult to the JSONL replay log. Returns path."""
    log_path = RUNTIME_LOGS_DIR / "intelligence_replay.jsonl"
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(payload) + "\n")
    return str(log_path)


def _build_event(req: AssessRequest) -> IntelligenceEvent:
    """Normalise an AssessRequest into an IntelligenceEvent."""
    try:
        source = SourceSystem(req.source_system.upper())
    except ValueError:
        source = SourceSystem.EXTERNAL

    return IntelligenceEvent(
        user_id=req.user_id,
        action=req.action.upper(),
        resource=req.resource,
        timestamp=req.timestamp,
        reason=req.reason,
        authorized=req.authorized,
        auth_reason=req.auth_reason,
        granted_scopes=req.granted_scopes,
        source_system=source,
        metadata=req.metadata,
    )


def _run_pipeline(event: IntelligenceEvent) -> AssessResponse:
    """Execute the full intelligence pipeline for a given event."""
    logger.info("[Stage 1] Event ingested: event_id=%s user=%s", event.event_id, event.user_id)

    persist_event(event)
    # Stage 2 — AI/ML Assessment
    assessment = assess(event)
    save_assessment(assessment)
    logger.info(
        "[Stage 2] Assessment: risk=%s action=%s trace_id=%s",
        assessment.risk.value,
        assessment.recommended_action.value,
        assessment.trace_id,
    )

    # Stage 3 — Decision Gate
    decision = decide(event, assessment)
    if decision.outcome.value in {"DENY", "FLAG"}:
        create_alert(event.event_id, "high" if decision.outcome.value == "DENY" else "medium",
                     "decision", decision.reason)
    logger.info("[Stage 3] Decision: outcome=%s event_id=%s", decision.outcome.value, event.event_id)

    # Stage 4 — Advisory Evidence Recording
    evidence = append(event, decision, assessment.risk.value)
    logger.info("[Stage 4] Evidence: block_id=%s tx_ref=%s", evidence.block_id, evidence.tx_ref)

    # Stage 5 — Verification
    verification = verify_record(event.event_id)
    logger.info(
        "[Stage 5] Verification: integrity_ok=%s event_id=%s",
        verification.integrity_ok,
        event.event_id,
    )

    # Stage 6 — VAJRA Audit Emit (adapter: LIVE or SIMULATED)
    vajra_audit = vajra_audit_adapter.call(
        event=event,
        assessment=assessment,
        decision=decision,
    )
    logger.info("[Stage 6] VAJRA audit emit: status=%s", vajra_audit.get("_status"))

    # Stage 7 — Observable Result
    result_payload = {
        "event_id": event.event_id,
        "trace_id": assessment.trace_id,
        "decision_outcome": decision.outcome.value,
        "risk": assessment.risk.value,
        "confidence": assessment.confidence,
        "integrity_ok": verification.integrity_ok,
        "tx_ref": evidence.tx_ref,
        "block_id": evidence.block_id,
        "model_id": assessment.model_id,
        "adapter_status": vajra_audit.get("_status"),
        "timestamp": event.timestamp,
        "observed_at": datetime.now(timezone.utc).isoformat(),
    }
    replay_log = _write_replay_log(result_payload)
    result_payload["replay_log"] = replay_log
    logger.info("[Stage 7] Result written: %s", replay_log)

    pipeline_complete = verification.integrity_ok and vajra_audit.get("_status") != "ERROR"
    if not verification.integrity_ok:
        status_detail = "Advisory evidence verification failed; protected workflow is incomplete."
    elif vajra_audit.get("_status") == "ERROR":
        status_detail = "VAJRA audit integration failed; only local advisory output is available."
    else:
        status_detail = (
            "Local advisory stages completed. This is not a protected workflow: "
            "TANTRA authorization, enforcement, and authoritative evidence were not verified."
        )

    return AssessResponse(
        event_id=event.event_id,
        trace_id=assessment.trace_id,
        stage1_event=event.model_dump(),
        stage2_assessment=assessment.model_dump(),
        stage3_decision=decision.model_dump(),
        stage4_evidence=evidence.model_dump(),
        stage5_verification=verification.model_dump(),
        stage6_vajra_audit=vajra_audit,
        stage7_result=result_payload,
        pipeline_status="ADVISORY_COMPLETE" if pipeline_complete else "INCOMPLETE",
        pipeline_status_detail=status_detail,
        protected_workflow_complete=False,
    )


# ── Routes ────────────────────────────────────────────────────────────────────

@router.post("/assess", response_model=AssessResponse, summary="Run full intelligence pipeline")
def assess_endpoint(req: AssessRequest) -> AssessResponse:
    """
    Run the complete VAJRA Intelligence pipeline:

    1. Normalise event
    2. AI/ML risk assessment (deterministic rule engine)
    3. Decision Gate (ALLOW / FLAG / DENY)
    4. Advisory evidence recording (hash-chained SQLite)
    5. Hash-chain verification
    6. VAJRA audit emit (LIVE or SIMULATED)
    7. Observable result (logged to replay JSONL)

    AI decision is **ADVISORY** — Cybersecurity enforcement authority is VAJRA.
    """
    init_db()
    event = _build_event(req)
    try:
        return _run_pipeline(event)
    except Exception as exc:
        logger.exception("Pipeline error for event_id=%s: %s", event.event_id, exc)
        raise HTTPException(status_code=500, detail=f"Pipeline error: {exc}") from exc


@router.get(
    "/verify/{event_id}",
    response_model=VerifyResponse,
    summary="Verify advisory evidence chain for an event",
)
def verify_endpoint(event_id: str) -> VerifyResponse:
    """Re-run Stage 5 verification on an existing advisory evidence record."""
    result = verify_record(event_id)
    return VerifyResponse(
        event_id=result.event_id,
        entry_found=result.entry_found,
        integrity_ok=result.integrity_ok,
        detail=result.detail,
        verified_at=result.verified_at,
        evidence_record=result.evidence_record.model_dump() if result.evidence_record else None,
    )


@router.get("/chain", response_model=ChainResponse, summary="Inspect full advisory evidence chain")
def chain_endpoint() -> ChainResponse:
    """Return all advisory evidence records and verify the full hash chain."""
    init_db()
    chain = get_full_chain()
    intact, detail = verify_chain()
    return ChainResponse(
        total_blocks=len(chain),
        chain_intact=intact,
        integrity_detail=detail,
        chain=[r.model_dump() for r in chain],
    )


@router.get("/health", response_model=HealthResponse, summary="Service health and adapter status")
def health_endpoint() -> HealthResponse:
    """
    Returns intelligence service liveness + the integration health matrix
    showing LIVE / SIMULATED / ERROR status for each VAJRA adapter.
    """
    probeable = {vajra_health_adapter.name, vajra_events_adapter.name}
    probeable.update(adapter.name for adapter in SOURCE_ADAPTERS)
    adapter_items = []
    for adapter in ALL_ADAPTERS:
        if adapter.name not in probeable:
            adapter_items.append(
                AdapterHealthItem(
                    name=adapter.name,
                    status=adapter.status.value,
                    endpoint=adapter.endpoint,
                    detail="Configured status only; governed request was not probed.",
                    observed=False,
                )
            )
            continue

        try:
            result = adapter.call(limit=1)
            observed_status = str(result.get("_status", adapter.status.value))
            detail = str(result.get("_error") or result.get("_note") or "")
        except Exception as exc:
            observed_status = "ERROR"
            detail = str(exc)[:200]
        adapter_items.append(
            AdapterHealthItem(
                name=adapter.name,
                status=observed_status,
                endpoint=adapter.endpoint,
                detail=detail,
                observed=True,
            )
        )

    overall_status = "degraded" if any(item.status == "ERROR" for item in adapter_items) else "ok"
    return HealthResponse(
        status=overall_status,
        service=settings.SERVICE_NAME,
        version=settings.SERVICE_VERSION,
        timestamp=time.time(),
        vajra_live_mode=settings.vajra_live,
        adapters=adapter_items,
    )


@router.get("/adapters", summary="Capability truth matrix")
def adapters_endpoint() -> dict:
    """
    Full capability truth matrix — shows the status of every VAJRA adapter.
    Status: LIVE | SIMULATED | ERROR | BLOCKED
    """
    return {
        "vajra_live_mode": settings.vajra_live,
        "vajra_base_url": settings.VAJRA_BASE_URL,
        "vajra_internal_url": bool(settings.VAJRA_INTERNAL_URL),  # masked — don't leak URL
        "adapters": [a.health() for a in ALL_ADAPTERS],
        "blockers": [
            {
                "id": "BLOCKER-001",
                "description": (
                    "No public VAJRA API endpoints accessible externally. "
                    "Set VAJRA_INTERNAL_URL in .env to flip all adapters to LIVE."
                ),
                "affected_adapters": ["vajra-event-stream", "vajra-audit-emit", "vajra-replay-verify"],
            }
        ],
    }


@router.post("/replay", response_model=ReplayResponse, summary="Replay pipeline on past event")
def replay_endpoint(req: ReplayRequest) -> ReplayResponse:
    """
    Re-fetch a past event from the advisory evidence store and re-run
    the assessment + decision pipeline to verify deterministic reproducibility.

    Note: the replay will create a NEW evidence record with a new block_id.
    The original record is not modified.
    """
    original = get_by_event_id(req.event_id)
    if original is None:
        raise HTTPException(
            status_code=404,
            detail=f"No advisory evidence record found for event_id={req.event_id!r}.",
        )

    # Reconstruct the complete normalized event, not a lossy evidence projection.
    stored_event = get_normalized_event(req.event_id)
    stored_assessment = get_assessment(req.event_id)
    if stored_event is None:
        stored_event = IntelligenceEvent(
            event_id=req.event_id, user_id=original.user_id, action=original.action,
            resource=original.resource, timestamp=original.timestamp,
            authorized=(original.decision_outcome != "DENY"),
            source_system=SourceSystem.SIMULATED,
        )
    event_data = stored_event.model_dump(exclude={"event_id"})
    event_data["metadata"] = {**stored_event.metadata, "replay_of": req.event_id}
    replayed_event = IntelligenceEvent(**event_data, event_id=str(uuid.uuid4()))

    try:
        report = _run_pipeline(replayed_event)
        comparison = {"comparable": False, "reason": "original assessment unavailable"}
        if stored_assessment:
            replay_hash = get_assessment(replayed_event.event_id)
            comparison = {
                "comparable": True,
                "same_model": stored_assessment[2] == report.stage2_assessment["model_id"],
                "original_hash": stored_assessment[1],
                "replay_hash": replay_hash[1] if replay_hash else None,
                "assessment_match": bool(replay_hash and stored_assessment[1] == replay_hash[1]),
                "model_id": report.stage2_assessment["model_id"],
            }
        return ReplayResponse(
            original_event_id=req.event_id,
            replayed=True,
            detail=f"Replay complete. New event_id={replayed_event.event_id}.",
            new_report={**report.model_dump(), "replay_comparison": comparison},
        )
    except Exception as exc:
        logger.exception("Replay error: %s", exc)
        return ReplayResponse(
            original_event_id=req.event_id,
            replayed=False,
            detail=f"Replay failed: {exc}",
        )


@router.get("/events", summary="Pull recent events from VAJRA (adapter)")
def events_endpoint(limit: int = 20) -> dict:
    """
    Pull recent events from VAJRA's event stream.
    Returns LIVE, SIMULATED, or ERROR status from the event adapter.
    """
    return vajra_events_adapter.call(limit=limit)


@router.get("/assessments", summary="List normalized assessments")
def assessments_endpoint(limit: int = 100) -> dict:
    """Return persisted evidence projections suitable for audit consumers."""
    return {"assessments": list_assessments(limit)}


@router.get("/evidence", summary="List advisory evidence")
def evidence_endpoint(limit: int = 100) -> dict:
    return {"evidence": [r.model_dump() for r in get_full_chain()][-max(1, min(limit, 1000)):] }


@router.get("/alerts", summary="List intelligence alerts")
def alerts_endpoint(limit: int = 100) -> dict:
    return {"alerts": list_alerts(limit)}


@router.get("/observability", summary="Polling and source observability")
def observability_endpoint() -> dict:
    cursors = get_source_cursors()
    return {
        "service": settings.SERVICE_NAME, "version": settings.SERVICE_VERSION,
        "sources": cursors, "adapter_count": len(ALL_ADAPTERS),
        "advisory_only": True, "transaction_submission": False,
    }


@router.get("/readiness", summary="BIQOS readiness truth board")
def readiness_endpoint() -> dict:
    """Return readiness claims with explicit evidence and integration boundaries."""
    live_sources = bool(
        settings.BLOCKCHAIN_API_URL
        or settings.WALLET_API_URL
        or settings.BRIDGE_API_URL
        or settings.ADMIN_API_URL
    )
    return {
        "statuses": [
            {
                "requirement": "Deterministic intelligence assessment",
                "status": "BUILT & VERIFIED",
                "reason": "Covered by the local intelligence test suite.",
                "evidence": "vajra-intelligence/tests/",
            },
            {
                "requirement": "Advisory evidence chain",
                "status": "BUILT & VERIFIED",
                "reason": "Local SQLite hash-chain persistence and verification are tested.",
                "evidence": "vajra-intelligence/tests/test_evidence.py",
            },
            {
                "requirement": "Security event correlation and incident records",
                "status": "BUILT & VERIFIED",
                "reason": "Deterministic deduplication and actor/resource/window correlation are tested.",
                "evidence": "vajra-intelligence/intelligence/correlation.py",
            },
            {
                "requirement": "Integration dependency map",
                "status": "BUILT & VERIFIED",
                "reason": "Dependency states are probed from configured endpoints and never assumed.",
                "evidence": "vajra-intelligence/intelligence/governed.py",
            },
            {
                "requirement": "Protected VAJRA source observation",
                "status": "BUILT NOT VERIFIED" if live_sources else "SIMULATED",
                "reason": (
                    "At least one source URL is configured but live integration evidence is pending."
                    if live_sources
                    else "No approved source URL is configured; adapters remain simulated."
                ),
                "evidence": "vajra-intelligence/config.py",
            },
            {
                "requirement": "Identity and permission enforcement",
                "status": "BUILT NOT VERIFIED" if settings.permissions_live else "BLOCKED",
                "reason": (
                    "A permission endpoint is configured; the authoritative response is not yet proven."
                    if settings.permissions_live
                    else "No approved authoritative permission contract is exposed to this layer."
                ),
                "evidence": "BLOCKER-001 / PERMISSION_API_URL",
            },
            {
                "requirement": "TANTRA governed enforcement",
                "status": "BUILT NOT VERIFIED" if settings.tantra_live else "BLOCKED",
                "reason": (
                    "A TANTRA endpoint is configured; governed execution proof is pending."
                    if settings.tantra_live
                    else "No verified governed execution contract is available to the intelligence layer."
                ),
                "evidence": "BLOCKER-001 / TANTRA_API_URL",
            },
            {
                "requirement": "Recovery and reinstatement",
                "status": "BUILT NOT VERIFIED" if settings.recovery_live else "BLOCKED",
                "reason": (
                    "A recovery endpoint is configured; restart and reinstatement proof is pending."
                    if settings.recovery_live
                    else "No approved recovery API or runtime proof is available."
                ),
                "evidence": "BLOCKER-001 / RECOVERY_API_URL",
            },
            {
                "requirement": "Live financial or asset settlement",
                "status": "NOT IN SCOPE",
                "reason": "This layer is advisory and read-only; it submits no transactions.",
                "evidence": "vajra-intelligence/adapters/",
            },
        ],
        "advisory_only": True,
        "transaction_submission": False,
    }


@router.post("/poll", summary="Poll configured read-only sources")
def poll_endpoint(limit: int = 100) -> dict:
    return poll_once(max(1, min(limit, settings.POLL_BATCH_SIZE)))


# ── Security correlation ─────────────────────────────────────────────────────

@router.post("/correlate", summary="Correlate a security signal into an incident")
def correlate_endpoint(req: SecurityEventRequest) -> dict:
    """
    Ingest one security signal. Duplicate event IDs are suppressed and the
    signal is grouped into an explainable incident. No enforcement is performed.
    """
    event_kwargs: dict = {
        "actor": req.actor,
        "action": req.action,
        "resource": req.resource,
        "severity": req.severity,
        "confidence": req.confidence,
        "source_system": req.source_system,
        "evidence_ref": req.evidence_ref,
        "rationale": req.rationale,
        "proposed_action": req.proposed_action,
        "metadata": req.metadata,
    }
    if req.event_id:
        event_kwargs["event_id"] = req.event_id
    if req.timestamp:
        event_kwargs["timestamp"] = req.timestamp
    if req.trace_id:
        event_kwargs["trace_id"] = req.trace_id
    event = SecurityEvent(**event_kwargs)
    incident = ingest_security_event(event)
    return {
        "incident": incident.model_dump(),
        "advisory_only": True,
        "enforcement_executed": False,
    }


@router.get("/incidents", summary="List correlated incidents")
def incidents_endpoint(limit: int = 100) -> dict:
    return {
        "incidents": [i.model_dump() for i in list_incidents(limit)],
        "summary": incident_summary(),
        "advisory_only": True,
    }


@router.get("/incidents/{incident_id}", summary="Inspect one correlated incident")
def incident_endpoint(incident_id: str) -> dict:
    incident = get_incident(incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found.")
    return {"incident": incident.model_dump(), "advisory_only": True}


# ── Governed integration (TANTRA / permissions / recovery) ───────────────────

@router.post("/governance/authorize", summary="Ask TANTRA for a bounded authorization decision")
def governance_authorize_endpoint(req: GovernanceAuthorizeRequest) -> dict:
    """
    Forward a bounded request to the approved TANTRA endpoint.

    This endpoint never executes the action. If TANTRA is unconfigured the
    response is BLOCKED; if it is unreachable the response is FAIL_SAFE_DENY.
    """
    payload = {
        "actor": req.actor,
        "action": req.action,
        "resource": req.resource,
        "reason": req.reason,
        "trace_id": req.trace_id,
        "incident_id": req.incident_id,
        "bounded": req.bounded,
        "requested_by": "vajra-intelligence",
        "metadata": req.metadata,
    }
    result = authorize(payload)
    return {
        "request": payload,
        "tantra": result,
        "network_action_executed": False,
        "advisory_only": True,
    }


@router.get("/permissions", summary="Query the approved permission contract")
def permissions_endpoint(actor: str) -> dict:
    return {
        "actor": actor,
        "permissions": permissions(actor),
        "configured": permission_adapter.configured,
        "advisory_only": True,
    }


@router.get("/recovery", summary="Query the approved recovery/reinstatement status")
def recovery_endpoint() -> dict:
    return {
        "recovery": recovery_status(),
        "configured": recovery_adapter.configured,
        "advisory_only": True,
    }


@router.get("/dependencies", summary="Integration dependency map with honest states")
def dependencies_endpoint() -> dict:
    return build_dependency_map()


@router.get("/governance/status", summary="Governed integration configuration status")
def governance_status_endpoint() -> dict:
    return {
        "tantra": {
            "configured": tantra_adapter.configured,
            "status": tantra_adapter.status,
            "endpoint": tantra_adapter.base_url or "NOT CONFIGURED",
        },
        "permissions": {
            "configured": permission_adapter.configured,
            "status": permission_adapter.status,
            "endpoint": permission_adapter.base_url or "NOT CONFIGURED",
        },
        "recovery": {
            "configured": recovery_adapter.configured,
            "status": recovery_adapter.status,
            "endpoint": recovery_adapter.base_url or "NOT CONFIGURED",
        },
        "incidents": incident_summary(),
        "advisory_only": True,
        "enforcement_executed": False,
    }
