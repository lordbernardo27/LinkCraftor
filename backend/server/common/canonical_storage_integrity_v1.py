"""Shared strict JSON and storage path integrity utilities."""

from pathlib import Path



class CanonicalStoragePathError(RuntimeError):

    """Storage path failed canonical integrity validation."""



def _strict_recovery_journal_pairs_v1(pairs):

    result = {}

    for key, value in pairs:

        if key in result:
            raise ValueError(
                "Duplicate recovery journal JSON key."
            )

        result[key] = value

    return result



def _reject_recovery_journal_constant_v1(value):

    raise ValueError(
        "Invalid recovery journal numeric constant."
    )



def _strict_recovery_journal_float_v1(value):

    import math

    number = float(value)

    if not math.isfinite(number):

        raise ValueError(
            "Non-finite recovery journal numeric value."
        )

    return number



def require_safe_canonical_storage_path_v1(
    path, *, directory=False, allow_missing=False
):
    import stat

    path = Path(path).absolute()

    if ".." in path.parts:
        raise CanonicalStoragePathError(
            "Recovery journal path traversal prohibited."
        )

    for component in (*reversed(path.parents), path):

        try:
            info = component.lstat()

        except FileNotFoundError:

            if allow_missing:
                continue

            raise CanonicalStoragePathError(
                "Required recovery journal path missing."
            ) from None

        except OSError as exc:

            raise CanonicalStoragePathError(
                "Recovery journal path inaccessible."
            ) from exc

        if (
            stat.S_ISLNK(info.st_mode)
            or getattr(info, "st_file_attributes", 0) & 0x400
        ):

            raise CanonicalStoragePathError(
                "Recovery journal storage redirection prohibited."
            )

        if component != path or directory:

            if not stat.S_ISDIR(info.st_mode):

                raise CanonicalStoragePathError(
                    "Invalid recovery journal directory."
                )

        elif not stat.S_ISREG(info.st_mode):

            raise CanonicalStoragePathError(
                "Recovery journal is not a regular file."
            )

    return path

