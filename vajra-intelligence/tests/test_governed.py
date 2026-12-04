"""
tests/test_governed.py — Governed integration boundary tests.

Proves:
  ✓ Unconfigured TANTRA/permissions/recovery are BLOCKED, never LIVE
  ✓ A failed governed call is FAIL_SAFE_DENY and executes nothing
  ✓ The dependency map reports honest states
  ✓ The API exposes governance/correlation endpoints
"""
from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

from intelligence import governed


class TestGovernedBoundary:
    def test_unconfigured_tantra_is_blocked(self, monkeypatch):
        monkeypatch.setattr(governed.settings, "TANTRA_API_URL", "")
        result = governed.authorize({"actor": "a", "action": "TRANSFER", "resource": "r"})
        assert result["_status"] == "BLOCKED"
        assert result["executed"] is False

    def test_failed_tantra_is_fail_safe_deny(self, monkeypatch):
        monkeypatch.setattr(governed.settings, "TANTRA_API_URL", "http://127.0.0.1:9")
        result = governed.authorize({"actor": "a", "action": "TRANSFER", "resource": "r"})
        assert result["_status"] == "ERROR"
        assert result["decision"] == "FAIL_SAFE_DENY"
        assert result["executed"] is False

    def test_dependency_map_marks_unconfigured_sources(self, monkeypatch):
        monkeypatch.setattr(governed.settings, "BLOCKCHAIN_API_URL", "")
        monkeypatch.setattr(governed.settings, "TANTRA_API_URL", "")
        dependency_map = governed.build_dependency_map()
        by_name = {service["name"]: service for service in dependency_map["services"]}
        assert by_name["relay-chain"]["status"] == "SIMULATED"
        assert by_name["tantra"]["status"] == "BLOCKED"
        assert dependency_map["advisory_only"] is True


class TestGovernedEndpoints:
    def test_correlate_endpoint_returns_incident(self, client: TestClient):
        payload = {
            "event_id": str(uuid.uuid4()),
            "actor": f"user-{uuid.uuid4()}",
            "action": "TRANSFER",
            "resource": "wallet",
            "severity": "HIGH",
            "evidence_ref": "ev-1",
            "rationale": "Large transfer.",
        }
        response = client.post("/intelligence/correlate", json=payload)
        assert response.status_code == 200
        body = response.json()
        assert body["incident"]["event_count"] == 1
        assert body["enforcement_executed"] is False

    def test_incidents_endpoint_returns_summary(self, client: TestClient):
        response = client.get("/intelligence/incidents")
        assert response.status_code == 200
        assert "summary" in response.json()

    def test_governance_status_reports_blocked(self, client: TestClient):
        response = client.get("/intelligence/governance/status")
        assert response.status_code == 200
        body = response.json()
        assert body["enforcement_executed"] is False
        assert body["tantra"]["configured"] is False

    def test_governance_authorize_never_executes(self, client: TestClient):
        response = client.post(
            "/intelligence/governance/authorize",
            json={"actor": "a", "action": "TRANSFER", "resource": "r"},
        )
        assert response.status_code == 200
        assert response.json()["network_action_executed"] is False

    def test_dependencies_endpoint(self, client: TestClient):
        response = client.get("/intelligence/dependencies")
        assert response.status_code == 200
        assert "services" in response.json()

    def test_readiness_reports_blocked_not_live(self, client: TestClient):
        response = client.get("/intelligence/readiness")
        statuses = {item["requirement"]: item["status"] for item in response.json()["statuses"]}
        assert statuses["TANTRA governed enforcement"] == "BLOCKED"
