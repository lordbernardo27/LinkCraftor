from __future__ import annotations

"""
Historical Phase 4.5B UKPI runtime verification entrypoint.

Retired during COMPLETE UKPI REMOVAL.

This legacy script must not create jobs, execute workers,
modify job state, or certify the old runtime infrastructure.
"""


def main() -> None:
    raise RuntimeError(
        "LEGACY_UKPI_RUNTIME_VERIFIER_RETIRED"
    )


if __name__ == "__main__":
    main()
