"""
tests/test_correlation.py — Security event correlation and incident tests.

Proves:
  ✓ Events with the same actor+resource inside the window merge into one incident
  ✓ Duplicate event IDs are suppressed (idempotency)
  ✓ Evidence gaps are recorded instead of being hidden
  ✓ HIGH/CRITICAL or privileged actions require TANTRA
  ✓ Correlation is deterministic and never executes enforcement
"""
from __future__ import annotations

import uuid

from intelligence import correlation
from intelligence.correlation import SecurityEvent


def _event(**overrides) -> SecurityEvent:
    base = {
        "event_id": str(uuid.uuid4()),
        "actor": "wallet-abc",
        "action": "READ",
        "resource": "financial_data",
        "severity": "LOW",
        "confidence": 0.4,
        "trace_id": str(uuid.uuid4()),
        "evidence_ref": "ev-ref-1",
        "rationale": "Observed read.",
    }
    base.update(overrides)
    return SecurityEvent(**base)


class TestCorrelation:
    def test_single_event_creates_open_incident(self):
        incident = correlation.ingest(_event(actor=f"single-{uuid.uuid4()}"))
        assert incident.status == "OPEN"
        assert incident.event_count == 1
        assert incident.duplicate_count == 0

    def test_same_actor_resource_merges(self):
        actor = f"merge-{uuid.uuid4()}"
        first = correlation.ingest(_event(actor=actor))
        second = correlation.ingest(_event(actor=actor))
        assert first.incident_id == second.incident_id
        assert second.event_count == 2

    def test_duplicate_event_id_suppressed(self):
        actor = f"dup-{uuid.uuid4()}"
        duplicate_id = str(uuid.uuid4())
        first = correlation.ingest(_event(actor=actor, event_id=duplicate_id))
        second = correlation.ingest(_event(actor=actor, event_id=duplicate_id))
        assert first.incident_id == second.incident_id
        assert second.event_count == 1
        assert second.duplicate_count == 1

    def test_evidence_gap_recorded_when_missing(self):
        incident = correlation.ingest(
            _event(actor=f"gap-{uuid.uuid4()}", evidence_ref="", rationale="")
        )
        assert incident.evidence_gaps
        assert any("evidence" in gap.lower() for gap in incident.evidence_gaps)

    def test_high_severity_requires_tantra(self):
        incident = correlation.ingest(
            _event(actor=f"high-{uuid.uuid4()}", severity="CRITICAL")
        )
        assert incident.tantra_required is True
        assert incident.proposed_action == "DENY"
        assert incident.risk_score >= 90

    def test_privileged_action_requires_tantra(self):
        incident = correlation.ingest(
            _event(actor=f"priv-{uuid.uuid4()}", action="TRANSFER", severity="LOW")
        )
        assert incident.tantra_required is True

    def test_incident_never_claims_enforcement(self):
        incident = correlation.ingest(_event(actor=f"adv-{uuid.uuid4()}"))
        dumped = incident.model_dump()
        assert "executed" not in dumped
        assert dumped["proposed_action"] in {"REVIEW", "DENY"}
