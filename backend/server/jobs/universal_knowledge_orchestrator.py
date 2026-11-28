"""
Retired Universal Knowledge Processing Infrastructure orchestrator.

The legacy job creator, queue, ledger, lifecycle updater and runtime
registration functions have been permanently disabled.

Canonical Universal Job submission and orchestration are implemented
in their dedicated current modules.

This file remains only to reject legacy execution attempts.
"""

from __future__ import annotations

LEGACY_UKPI_ORCHESTRATOR_RETIRED = True

__all__ = ()


def __getattr__(name: str):
    if name.startswith("__") and name.endswith("__"):
        raise AttributeError(name)

    raise RuntimeError(
        "LEGACY_UKPI_ORCHESTRATOR_RETIRED: " + name
    )
