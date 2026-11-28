from __future__ import annotations

"""
Historical LinkCraftor UKPI execution/verification script.
Retired during COMPLETE UKPI REMOVAL.
This entrypoint must not create legacy jobs, run workers,
change queues, modify stores, or issue runtime certification.
"""


def main() -> None:
    raise RuntimeError(
        "LEGACY_UKPI_INTEGRITY_REGISTRATION_VERIFIER_RETIRED"
    )


if __name__ == "__main__":
    main()
