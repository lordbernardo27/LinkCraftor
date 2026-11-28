from __future__ import annotations

"""
Historical Phase 2C Universal Job Envelope verification.

Retired during COMPLETE UKPI REMOVAL.

The original verification used legacy UKPI status/queue
interfaces and could create a UDARE verification job.

This historical entrypoint is disabled.
"""


def main() -> None:
    raise RuntimeError(
        "LEGACY_UKPI_PHASE2C_VERIFIER_RETIRED"
    )


if __name__ == "__main__":
    main()
