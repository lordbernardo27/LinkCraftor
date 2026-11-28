from __future__ import annotations

"""
Retired legacy UKPI runtime compatibility module.

The filename remains for historical source-path
and Universal Runtime foundation compatibility.

This module is not an execution authority.

Legacy job, queue, worker, batch, retry,
completion-gate and certification operations
are disabled.
"""

LEGACY_UKPI_RETIRED = True

RETIREMENT_REASON = "COMPLETE_UKPI_REMOVAL"


def __getattr__(name: str):
    raise RuntimeError(
        "LEGACY_UKPI_RUNTIME_RETIRED: " + str(name)
    )
