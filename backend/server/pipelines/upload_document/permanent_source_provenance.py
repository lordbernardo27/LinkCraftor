from __future__ import annotations

from pathlib import Path


class PermanentSourceProvenanceError(RuntimeError):
    """Uploaded extraction provenance is not authoritative."""


def verify_permanent_source_provenance(
    *,
    extraction_source_path: str,
    workspace_directory: str | Path,
    stored_name: str,
) -> Path:
    """
    Validate extraction provenance against committed source storage.

    This function is read-only and cannot authorize an upload
    commit, rollback, retry, or journal advancement.
    """

    if (
        not isinstance(stored_name, str)
        or not stored_name
        or stored_name in {".", ".."}
        or Path(stored_name).name != stored_name
        or "/" in stored_name
        or chr(92) in stored_name
        or ":" in stored_name
        or any(ord(char) < 32 for char in stored_name)
    ):
        raise PermanentSourceProvenanceError(
            "Invalid permanent stored filename."
        )

    if (
        not isinstance(extraction_source_path, str)
        or not extraction_source_path.strip()
    ):
        raise PermanentSourceProvenanceError(
            "Extraction source path is missing."
        )

    if not isinstance(workspace_directory, (str, Path)):
        raise PermanentSourceProvenanceError(
            "Invalid workspace storage directory."
        )

    directory = Path(workspace_directory)

    if (
        not directory.is_absolute()
        or directory.is_symlink()
        or not directory.is_dir()
    ):
        raise PermanentSourceProvenanceError(
            "Permanent workspace storage directory is invalid."
        )

    expected = directory / stored_name
    supplied = Path(extraction_source_path)

    if (
        not supplied.is_absolute()
        or supplied.is_symlink()
        or expected.is_symlink()
    ):
        raise PermanentSourceProvenanceError(
            "Non-absolute or unsafe extraction provenance."
        )

    try:
        expected_resolved = expected.resolve(strict=True)
        supplied_resolved = supplied.resolve(strict=True)
        directory_resolved = directory.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise PermanentSourceProvenanceError(
            "Permanent source path cannot be resolved."
        ) from exc

    if expected_resolved.parent != directory_resolved:
        raise PermanentSourceProvenanceError(
            "Source escapes its workspace directory."
        )

    if supplied_resolved != expected_resolved:
        raise PermanentSourceProvenanceError(
            "Extraction source differs from committed source."
        )

    if not expected_resolved.is_file():
        raise PermanentSourceProvenanceError(
            "Committed upload source file is missing."
        )

    return expected_resolved
