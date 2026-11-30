"""Read-only, scoped Phase 3 dependency evidence verification."""

import json
import re
from pathlib import Path

from backend.server.architecture_registry.security_open_source_inventory import (
    SecurityOpenSourceInventory,
)


def verify_dependency_inventory(project_root, inventory_path):
    root = Path(project_root)
    inventory_path = Path(inventory_path)

    outcome = {
        "component_id": "3.1.12",
        "verification_scope": [
            "package-lock.json",
            "backend/requirements.txt",
            "requirements.txt",
        ],
        "expected_count": None,
        "stored_count": None,
        "missing_count": None,
        "extra_count": None,
        "mismatch_count": None,
        "verified": False,
        "reason": "verification-incomplete",
    }

    try:
        payload = json.loads(
            inventory_path.read_text(encoding="utf-8-sig")
        )
        records = payload["components"]

        if not isinstance(records, dict):
            raise ValueError("invalid inventory collection")

        if (
            payload.get("architecture_id")
            != "platform-security-architecture"
            or payload.get("component_id") != "3.1.12"
            or payload.get("schema_version") != "1.0.0"
        ):
            raise ValueError("invalid inventory identity")

        expected = {}

        def normalize(value):
            return str(value).strip() if value is not None else ""

        def add(item):
            identifier = item["security_open_source_id"]
            if identifier in expected:
                raise ValueError("duplicate dependency identity")
            expected[identifier] = item

        lock = json.loads(
            (root / "package-lock.json").read_text(
                encoding="utf-8-sig"
            )
        )
        package = json.loads(
            (root / "package.json").read_text(
                encoding="utf-8-sig"
            )
        )

        packages = lock.get("packages")
        if not isinstance(packages, dict):
            raise ValueError("invalid lockfile packages")

        runtime = package.get("dependencies") or {}
        development = package.get("devDependencies") or {}
        optional = package.get("optionalDependencies") or {}

        if not all(
            isinstance(part, dict)
            for part in (runtime, development, optional)
        ):
            raise ValueError("invalid dependency declarations")

        for package_path, entry in packages.items():
            if not package_path:
                continue

            if not isinstance(entry, dict):
                raise ValueError("invalid npm package entry")

            name = (
                SecurityOpenSourceInventory
                ._npm_package_name_from_path(package_path)
            )
            if not name:
                continue

            resolved = normalize(entry.get("version"))
            declared = ""
            direct = False
            dev = bool(entry.get("dev"))
            opt = bool(entry.get("optional"))
            scope = "transitive"

            if name in runtime:
                direct = True
                scope = "runtime"
                declared = normalize(runtime[name])

            if name in development:
                direct = True
                dev = True
                scope = "development"
                declared = normalize(development[name])

            if name in optional:
                direct = True
                opt = True
                scope = "optional"
                declared = normalize(optional[name])

            if not direct and opt:
                scope = "optional"

            identifier = SecurityOpenSourceInventory.deterministic_id(
                ecosystem="npm",
                package_name=name,
                version_identity=resolved or declared or "unknown",
                provenance=package_path,
            )

            add({
                "security_open_source_id": identifier,
                "ecosystem": "npm",
                "package_name": name,
                "resolved_version": resolved or None,
                "version_spec": declared or None,
                "dependency_scope": scope,
                "direct_dependency": direct,
                "development_dependency": dev,
                "optional_dependency": opt,
                "manifest_path": "package-lock.json",
                "source_authority": "npm-package-lock",
                "package_path": package_path,
            })

        for relative in (
            "backend/requirements.txt",
            "requirements.txt",
        ):
            for raw_line in (
                (root / relative).read_text(
                    encoding="utf-8-sig"
                ).splitlines()
            ):
                line = raw_line.strip()

                if not line or line.startswith(("#", "-")):
                    continue

                match = re.match(
                    r"^([A-Za-z0-9_.\-]+)(.*)$",
                    line,
                )
                if not match:
                    raise ValueError("unsupported requirement")

                name = match.group(1)
                spec = match.group(2).strip() or None
                resolved = None

                if spec and spec.startswith("=="):
                    exact = spec[2:].strip()
                    if exact and "," not in exact:
                        resolved = exact

                identifier = SecurityOpenSourceInventory.deterministic_id(
                    ecosystem="pypi",
                    package_name=name,
                    version_identity=resolved or spec or "unversioned",
                    provenance=relative,
                )

                add({
                    "security_open_source_id": identifier,
                    "ecosystem": "pypi",
                    "package_name": name,
                    "resolved_version": resolved,
                    "version_spec": spec,
                    "dependency_scope": "runtime",
                    "direct_dependency": True,
                    "development_dependency": False,
                    "optional_dependency": False,
                    "manifest_path": relative,
                    "source_authority": "python-requirements",
                })

        expected_ids = set(expected)
        stored_ids = set(records)

        missing = expected_ids - stored_ids
        extra = stored_ids - expected_ids
        mismatches = 0

        for identifier in expected_ids & stored_ids:
            actual = records[identifier]
            wanted = expected[identifier]

            if not isinstance(actual, dict):
                mismatches += 1
                continue

            if (
                actual.get("architecture_id")
                != "platform-security-architecture"
                or actual.get("component_id") != "3.1.12"
                or any(
                    actual.get(field) != value
                    for field, value in wanted.items()
                )
            ):
                mismatches += 1

        outcome.update({
            "expected_count": len(expected),
            "stored_count": len(records),
            "missing_count": len(missing),
            "extra_count": len(extra),
            "mismatch_count": mismatches,
        })

        outcome["verified"] = (
            not missing
            and not extra
            and mismatches == 0
        )
        outcome["reason"] = (
            "scoped-manifest-consistency-verified"
            if outcome["verified"]
            else "manifest-inventory-inconsistent"
        )

    except (OSError, ValueError, KeyError, TypeError) as exc:
        outcome["reason"] = (
            "verification-error-" + type(exc).__name__
        )

    return outcome
