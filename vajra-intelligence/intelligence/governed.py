"""
intelligence/governed.py — Approved governed-integration adapters + dependency map.

Boundary rules enforced here:

- Empty endpoint configuration means BLOCKED. It is never reported as LIVE.
- Any transport/HTTP failure is FAIL-SAFE: no privileged action is executed.
- This module never submits a transaction and never bypasses TANTRA.
"""
from __future__ import annotations

import time
from typing import Any

import httpx

from config import settings


class GovernedEndpoint:
    """Thin, fail-safe client for an approved governed endpoint."""

    name: str = "governed"
    url_setting: str = ""
    path_setting: str = ""

    @property
    def base_url(self) -> str:
        return str(getattr(settings, self.url_setting, "") or "")

    @property
    def path(self) -> str:
        return str(getattr(settings, self.path_setting, "") or "")

    @property
    def configured(self) -> bool:
        return bool(self.base_url)

    @property
    def status(self) -> str:
        return "CONFIGURED" if self.configured else "BLOCKED"

    def call(
        self,
        method: str = "GET",
        payload: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if not self.configured:
            return {
                "_status": "BLOCKED",
                "_adapter": self.name,
                "decision": "UNVERIFIED",
                "detail": f"{self.url_setting} is not configured; no approved contract is available.",
                "executed": False,
            }
        started = time.perf_counter()
        try:
            response = httpx.request(
                method.upper(),
                f"{self.base_url}{self.path}",
                json=payload if method.upper() != "GET" else None,
                params=params,
                timeout=settings.VAJRA_TIMEOUT_SECONDS,
                headers={"Authorization": f"Bearer {settings.VAJRA_API_KEY}"}
                if settings.VAJRA_API_KEY
                else {},
            )
            response.raise_for_status()
            try:
                body = response.json()
            except ValueError:
                body = {"raw": response.text[:500]}
            return {
                **body,
                "_status": "LIVE",
                "_adapter": self.name,
                "latency_ms": round((time.perf_counter() - started) * 1000, 2),
                "executed": False,
            }
        except (httpx.HTTPError, ValueError) as exc:
            return {
                "_status": "ERROR",
                "_adapter": self.name,
                "decision": "FAIL_SAFE_DENY",
                "detail": str(exc)[:300],
                "latency_ms": round((time.perf_counter() - started) * 1000, 2),
                "executed": False,
            }


class TantraAdapter(GovernedEndpoint):
    name = "tantra"
    url_setting = "TANTRA_API_URL"
    path_setting = "TANTRA_AUTHORIZE_PATH"


class PermissionAdapter(GovernedEndpoint):
    name = "permissions"
    url_setting = "PERMISSION_API_URL"
    path_setting = "PERMISSION_QUERY_PATH"


class RecoveryAdapter(GovernedEndpoint):
    name = "recovery"
    url_setting = "RECOVERY_API_URL"
    path_setting = "RECOVERY_STATUS_PATH"


tantra_adapter = TantraAdapter()
permission_adapter = PermissionAdapter()
recovery_adapter = RecoveryAdapter()


def authorize(payload: dict[str, Any]) -> dict[str, Any]:
    """
    Ask TANTRA for an authorization decision.

    The response is advisory to the caller; this function never performs the
    bounded action. If TANTRA is unavailable the decision is FAIL_SAFE_DENY.
    """
    result = tantra_adapter.call(method="POST", payload=payload)
    result.setdefault("network_action_executed", False)
    return result


def permissions(actor: str) -> dict[str, Any]:
    return permission_adapter.call(method="GET", params={"actor": actor})


def recovery_status() -> dict[str, Any]:
    return recovery_adapter.call(method="GET")


# ── Dependency map ────────────────────────────────────────────────────────────

def _probe(name: str, base: str, path: str, governed: bool = False) -> dict[str, Any]:
    if not base:
        return {
            "name": name,
            "status": "BLOCKED" if governed else "SIMULATED",
            "endpoint": f"{base}{path}",
            "latency_ms": None,
            "detail": (
                "No approved endpoint configured."
                if governed
                else "No read-only endpoint configured; observation is simulated."
            ),
            "governed": governed,
        }
    started = time.perf_counter()
    try:
        response = httpx.get(f"{base}{path}", timeout=settings.VAJRA_TIMEOUT_SECONDS)
        response.raise_for_status()
        return {
            "name": name,
            "status": "LIVE",
            "endpoint": f"{base}{path}",
            "latency_ms": round((time.perf_counter() - started) * 1000, 2),
            "detail": "Successful health response.",
            "governed": governed,
        }
    except (httpx.HTTPError, ValueError) as exc:
        return {
            "name": name,
            "status": "ERROR",
            "endpoint": f"{base}{path}",
            "latency_ms": round((time.perf_counter() - started) * 1000, 2),
            "detail": str(exc)[:300],
            "governed": governed,
        }


def build_dependency_map() -> dict[str, Any]:
    """Probe every configured integration and return honest connection states."""
    relay_base = settings.BLOCKCHAIN_API_URL or settings.VAJRA_INTERNAL_URL
    services = [
        _probe("relay-chain", relay_base, "/api/health"),
        _probe("wallet", settings.WALLET_API_URL, "/health"),
        _probe("bridge", settings.BRIDGE_API_URL, "/health"),
        _probe("admin", settings.ADMIN_API_URL, "/api/v1/health"),
        _probe("tantra", settings.TANTRA_API_URL, "/health", governed=True),
        _probe("permissions", settings.PERMISSION_API_URL, "/health", governed=True),
        _probe("recovery", settings.RECOVERY_API_URL, "/health", governed=True),
        {
            "name": "intelligence",
            "status": "LIVE",
            "endpoint": f"http://127.0.0.1:{settings.PORT}/intelligence/health",
            "latency_ms": 0.0,
            "detail": "Local advisory service is serving this response.",
            "governed": False,
        },
        {
            "name": "advisory-evidence",
            "status": "LIVE",
            "endpoint": str(settings.EVIDENCE_DB_PATH),
            "latency_ms": 0.0,
            "detail": "Local hash-chained SQLite evidence store (not authoritative VAJRA evidence).",
            "governed": False,
        },
    ]
    return {
        "generated_at": time.time(),
        "advisory_only": True,
        "services": services,
    }
