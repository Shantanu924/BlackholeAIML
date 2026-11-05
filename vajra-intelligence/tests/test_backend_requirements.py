from __future__ import annotations

import uuid
from adapters.read_only_sources import BlockchainAdapter
from intelligence.evidence import get_normalized_event, persist_event
from intelligence.models import IntelligenceEvent


def test_source_adapter_is_read_only_and_env_configured(monkeypatch):
    monkeypatch.setattr("config.settings.BLOCKCHAIN_API_URL", "https://node.example.test")
    class Response:
        def raise_for_status(self): pass
        def json(self): return {"events": [], "next_cursor": "1"}
    monkeypatch.setattr("httpx.get", lambda *args, **kwargs: Response())
    adapter = BlockchainAdapter()
    assert adapter.endpoint == "https://node.example.test/api/relay/events"
    assert not hasattr(adapter, "post")
    assert adapter.call(limit=1)["_status"] in {"LIVE", "ERROR"}


def test_normalized_event_persistence_is_idempotent():
    event = IntelligenceEvent(
        event_id=f"backend-requirements-{uuid.uuid4()}",
        user_id="wallet-test",
        action="READ",
        resource="public_report",
        timestamp="2026-10-16T00:00:00Z",
    )
    assert persist_event(event, "test-source") is True
    assert persist_event(event, "test-source") is False
    assert get_normalized_event(event.event_id).event_id == event.event_id
