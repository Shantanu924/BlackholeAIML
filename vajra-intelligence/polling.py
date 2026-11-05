"""Bounded, idempotent polling orchestration for read-only source adapters."""
from __future__ import annotations

import time
from typing import Any

from adapters.read_only_sources import SOURCE_ADAPTERS
from config import settings
from intelligence.evidence import persist_event, set_source_cursor
from intelligence.models import IntelligenceEvent, SourceSystem


def _normalize(raw: dict[str, Any], source: str) -> IntelligenceEvent:
    data = dict(raw)
    data.pop("_status", None)
    data.pop("_adapter", None)
    data.pop("_called_at", None)
    data.setdefault("source_system", source.upper())
    data.setdefault("timestamp", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    data.setdefault("user_id", "unknown")
    data.setdefault("action", "READ")
    data.setdefault("resource", "external_event")
    try:
        data["source_system"] = SourceSystem(str(data["source_system"]).upper())
    except ValueError:
        data["source_system"] = SourceSystem.EXTERNAL
    return IntelligenceEvent.model_validate(data)


def poll_once(limit: int = 100) -> dict[str, Any]:
    """Poll each configured source once and persist each event exactly once."""
    summary = {"sources": [], "events_seen": 0, "events_persisted": 0}
    from intelligence.evidence import get_source_cursors
    cursors = {row["source"]: row["cursor"] for row in get_source_cursors()}
    for adapter in SOURCE_ADAPTERS:
        response = {"_status": "ERROR", "_error": "not attempted", "events": []}
        for attempt in range(settings.MAX_RETRIES + 1):
            response = adapter.call(cursor=cursors.get(adapter.name), limit=limit)
            if response.get("_status") != "ERROR":
                break
            if attempt < settings.MAX_RETRIES:
                time.sleep(settings.RETRY_BACKOFF_SECONDS * (2 ** attempt))
        status = response.get("_status", "ERROR")
        events = response.get("events", [])
        persisted = 0
        for raw in events:
            try:
                event = _normalize(raw, adapter.name.split("-")[0])
                persisted += int(persist_event(event, adapter.name, response.get("next_cursor")))
            except (TypeError, ValueError):
                continue
        next_cursor = response.get("next_cursor", cursors.get(adapter.name))
        set_source_cursor(adapter.name, next_cursor, "ok" if status == "LIVE" else status.lower(),
                          response.get("_error"))
        summary["events_seen"] += len(events)
        summary["events_persisted"] += persisted
        summary["sources"].append({"source": adapter.name, "status": status,
                                   "persisted": persisted, "next_cursor": next_cursor})
    return summary
