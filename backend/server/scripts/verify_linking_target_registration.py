from __future__ import annotations

from backend.server.runtime.universal_runtime_registration import (
    get_runtime_registration,
)
from backend.server.pipelines.connect_domain.job_types import (
    LINKING_TARGET_PIPELINE_BATCH,
)
from backend.server.pipelines.connect_domain.linking_target_pipeline.runtime_registration import (
    ensure_linking_target_pipeline_registration,
)


def main() -> None:
    registration = ensure_linking_target_pipeline_registration()

    if not isinstance(registration, dict):
        raise RuntimeError(
            "Registration did not return a dictionary."
        )

    stored = get_runtime_registration(
        LINKING_TARGET_PIPELINE_BATCH
    )

    if stored is None:
        raise RuntimeError(
            "Canonical runtime registration was not found."
        )

    if isinstance(stored, dict):
        stored_job_type = stored.get("job_type")
    else:
        stored_job_type = getattr(stored, "job_type", None)

    if stored_job_type != LINKING_TARGET_PIPELINE_BATCH:
        raise RuntimeError(
            "Canonical runtime registration has an incorrect job type."
        )

    print(
        "LINKING_TARGET_PIPELINE_RUNTIME_REGISTRATION_VERIFIED"
    )
    print(
        f"JOB_TYPE={LINKING_TARGET_PIPELINE_BATCH}"
    )
    print("STATUS=registered")
    print("VERIFICATION_JOB_CREATED=NO")


if __name__ == "__main__":
    main()
