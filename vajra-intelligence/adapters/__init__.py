"""adapters/__init__.py — exports all adapter singletons."""
from adapters.vajra_health import vajra_health_adapter
from adapters.vajra_audit import vajra_audit_adapter
from adapters.vajra_replay import vajra_replay_adapter
from adapters.vajra_events import vajra_events_adapter
from adapters.read_only_sources import (
    blockchain_adapter, wallet_adapter, bridge_adapter, admin_adapter, SOURCE_ADAPTERS,
)

ALL_ADAPTERS = [
    vajra_health_adapter,
    vajra_audit_adapter,
    vajra_replay_adapter,
    vajra_events_adapter,
    *SOURCE_ADAPTERS,
]

__all__ = [
    "vajra_health_adapter",
    "vajra_audit_adapter",
    "vajra_replay_adapter",
    "vajra_events_adapter",
    "ALL_ADAPTERS",
    "blockchain_adapter", "wallet_adapter", "bridge_adapter", "admin_adapter",
    "SOURCE_ADAPTERS",
]
