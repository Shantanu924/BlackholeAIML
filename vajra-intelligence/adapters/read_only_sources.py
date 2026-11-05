"""Read-only adapters for externally hosted blockchain, wallet, bridge and admin APIs."""
from __future__ import annotations

import time
from typing import Any
import httpx

from adapters.base import BaseVajraAdapter
from config import settings
from intelligence.models import AdapterStatus


class ReadOnlySourceAdapter(BaseVajraAdapter):
    """GET-only source adapter. It intentionally has no mutation/submission API."""

    setting_name = ""
    path_setting = ""

    @property
    def base_url(self) -> str:
        return str(getattr(settings, self.setting_name, "") or "")

    @property
    def name(self) -> str:
        return self.setting_name.removesuffix("_API_URL").lower().replace("_", "-")

    @property
    def endpoint(self) -> str:
        path = str(getattr(settings, self.path_setting, "/events"))
        return f"{self.base_url or settings.VAJRA_BASE_URL}{path}"

    @property
    def status(self) -> AdapterStatus:
        return AdapterStatus.LIVE if self.base_url else AdapterStatus.SIMULATED

    def call(self, cursor: str | None = None, limit: int = 100, **_: Any) -> dict[str, Any]:
        if not self.base_url:
            return {"events": [], "next_cursor": cursor, "_adapter": self.name,
                    "_status": "SIMULATED", "_error": "source URL is not configured"}
        try:
            response = httpx.get(
                self.endpoint, params={"cursor": cursor, "limit": limit},
                headers={"Authorization": f"Bearer {settings.VAJRA_API_KEY}"}
                if settings.VAJRA_API_KEY else {},
                timeout=settings.VAJRA_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            body = response.json()
            return {**body, "_adapter": self.name, "_status": "LIVE", "_called_at": time.time()}
        except (httpx.HTTPError, ValueError) as exc:
            return {"events": [], "next_cursor": cursor, "_adapter": self.name,
                    "_status": "ERROR", "_error": str(exc)[:200], "_called_at": time.time()}


class BlockchainAdapter(ReadOnlySourceAdapter):
    setting_name = "BLOCKCHAIN_API_URL"
    path_setting = "BLOCKCHAIN_EVENTS_PATH"


class WalletAdapter(ReadOnlySourceAdapter):
    setting_name = "WALLET_API_URL"
    path_setting = "WALLET_EVENTS_PATH"


class BridgeAdapter(ReadOnlySourceAdapter):
    setting_name = "BRIDGE_API_URL"
    path_setting = "BRIDGE_EVENTS_PATH"


class AdminAdapter(ReadOnlySourceAdapter):
    setting_name = "ADMIN_API_URL"
    path_setting = "ADMIN_EVENTS_PATH"


blockchain_adapter = BlockchainAdapter()
wallet_adapter = WalletAdapter()
bridge_adapter = BridgeAdapter()
admin_adapter = AdminAdapter()
SOURCE_ADAPTERS = [blockchain_adapter, wallet_adapter, bridge_adapter, admin_adapter]
