from __future__ import annotations

import hashlib
import json
import re

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any, Dict, List, Optional


class SecurityOpenSourceInventory:

    ALLOWED_ECOSYSTEMS = {
        "npm",
        "pypi",
        "other",
    }

    ALLOWED_SCOPES = {
        "runtime",
        "development",
        "optional",
        "transitive",
        "unknown",
    }

    def __init__(
        self,
        path: Optional[Path] = None,
    ) -> None:

        if path is None:

            path = (
                Path(__file__).with_name("data")
                / "security_open_source_components.json"
            )

        self.path = Path(path)
        self._lock = RLock()
        self._data = self._load()


    @staticmethod
    def _now() -> str:

        return datetime.now(
            timezone.utc
        ).isoformat()


    @staticmethod
    def _normalize_text(
        value: Any,
    ) -> str:

        return str(
            value
            if value is not None
            else ""
        ).strip()


    @classmethod
    def deterministic_id(
        cls,
        *,
        ecosystem: str,
        package_name: str,
        version_identity: str,
        provenance: str = "",
    ) -> str:

        material = "|".join(
            [
                cls._normalize_text(
                    ecosystem
                ).lower(),
                cls._normalize_text(
                    package_name
                ).lower(),
                cls._normalize_text(
                    version_identity
                ),
                cls._normalize_text(
                    provenance
                ).lower(),
            ]
        )

        digest = hashlib.sha256(
            material.encode(
                "utf-8"
            )
        ).hexdigest()[:12].upper()

        return (
            "SEC-OSS-"
            + digest
        )


    def _empty(
        self,
    ) -> Dict[str, Any]:

        return {
            "schema_version":
                "1.0.0",
            "registry_name":
                "LinkCraftor Open-Source Component Inventory",
            "architecture_id":
                "platform-security-architecture",
            "component_id":
                "3.1.12",
            "inventory_role":
                "package-level-security-inventory",
            "dependency_authority_policy":
                "dependency-manifests-remain-authoritative",
            "software_inventory_boundary":
                "3.1.2-remains-broad-software-authority",
            "components": {},
        }


    def _load(
        self,
    ) -> Dict[str, Any]:

        if not self.path.exists():

            return self._empty()

        with self.path.open(
            "r",
            encoding="utf-8-sig",
        ) as handle:

            data = json.load(
                handle
            )

        if not isinstance(
            data,
            dict,
        ):

            raise ValueError(
                "open-source inventory root "
                "must be an object"
            )

        if not isinstance(
            data.get(
                "components"
            ),
            dict,
        ):

            raise ValueError(
                "open-source inventory "
                "components must be an object"
            )

        return data


    def _save(
        self,
    ) -> None:

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        temporary = (
            self.path.with_suffix(
                self.path.suffix
                + ".tmp"
            )
        )

        with temporary.open(
            "w",
            encoding="utf-8",
        ) as handle:

            json.dump(
                self._data,
                handle,
                indent=2,
                ensure_ascii=False,
                sort_keys=True,
            )

            handle.write(
                "\n"
            )

        temporary.replace(
            self.path
        )


    def register(
        self,
        record: Dict[str, Any],
        *,
        replace: bool = False,
    ) -> Dict[str, Any]:

        required = {
            "security_open_source_id",
            "ecosystem",
            "package_name",
            "dependency_scope",
            "manifest_path",
            "source_authority",
        }

        missing = (
            required
            - set(record)
        )

        if missing:

            raise ValueError(
                "open-source component missing "
                "required fields: "
                + ", ".join(
                    sorted(missing)
                )
            )

        security_id = self._normalize_text(
            record[
                "security_open_source_id"
            ]
        ).upper()

        if not security_id.startswith(
            "SEC-OSS-"
        ):

            raise ValueError(
                "security_open_source_id "
                "must start with SEC-OSS-"
            )

        ecosystem = self._normalize_text(
            record[
                "ecosystem"
            ]
        ).lower()

        if ecosystem not in (
            self.ALLOWED_ECOSYSTEMS
        ):

            raise ValueError(
                "invalid ecosystem"
            )

        package_name = self._normalize_text(
            record[
                "package_name"
            ]
        )

        if not package_name:

            raise ValueError(
                "package_name must not be empty"
            )

        scope = self._normalize_text(
            record[
                "dependency_scope"
            ]
        ).lower()

        if scope not in (
            self.ALLOWED_SCOPES
        ):

            raise ValueError(
                "invalid dependency_scope"
            )

        manifest_path = self._normalize_text(
            record[
                "manifest_path"
            ]
        )

        if not manifest_path:

            raise ValueError(
                "manifest_path must not be empty"
            )

        source_authority = self._normalize_text(
            record[
                "source_authority"
            ]
        )

        if not source_authority:

            raise ValueError(
                "source_authority must not be empty"
            )

        stored = deepcopy(
            record
        )

        stored[
            "security_open_source_id"
        ] = security_id

        stored[
            "ecosystem"
        ] = ecosystem

        stored[
            "package_name"
        ] = package_name

        stored[
            "dependency_scope"
        ] = scope

        stored[
            "manifest_path"
        ] = manifest_path

        stored[
            "source_authority"
        ] = source_authority

        stored[
            "asset_type"
        ] = "open-source-component"

        stored[
            "architecture_id"
        ] = (
            "platform-security-architecture"
        )

        stored[
            "component_id"
        ] = "3.1.12"

        now = self._now()

        with self._lock:

            existing = self._data[
                "components"
            ].get(
                security_id
            )

            if (
                existing is not None
                and not replace
            ):

                raise ValueError(
                    "open-source component "
                    "already exists: "
                    + security_id
                )

            if existing is not None:

                stored[
                    "first_seen_at"
                ] = (
                    existing.get(
                        "first_seen_at"
                    )
                    or now
                )

            if existing is None:

                stored[
                    "first_seen_at"
                ] = (
                    stored.get(
                        "first_seen_at"
                    )
                    or now
                )

            stored[
                "last_seen_at"
            ] = now

            self._data[
                "components"
            ][security_id] = stored

            self._save()

        return deepcopy(
            stored
        )


    def get(
        self,
        security_open_source_id: str,
    ) -> Dict[str, Any]:

        normalized = self._normalize_text(
            security_open_source_id
        ).upper()

        with self._lock:

            if normalized not in (
                self._data[
                    "components"
                ]
            ):

                raise KeyError(
                    "open-source component "
                    "not found: "
                    + normalized
                )

            return deepcopy(
                self._data[
                    "components"
                ][normalized]
            )


    def list(
        self,
        *,
        ecosystem: Optional[str] = None,
        package_name: Optional[str] = None,
        dependency_scope: Optional[str] = None,
        manifest_path: Optional[str] = None,
        direct_dependency: Optional[bool] = None,
    ) -> List[Dict[str, Any]]:

        with self._lock:

            records = deepcopy(
                list(
                    self._data[
                        "components"
                    ].values()
                )
            )

        text_filters = {
            "ecosystem":
                ecosystem,
            "package_name":
                package_name,
            "dependency_scope":
                dependency_scope,
            "manifest_path":
                manifest_path,
        }

        for field, value in (
            text_filters.items()
        ):

            if value is None:
                continue

            normalized = self._normalize_text(
                value
            ).lower()

            records = [
                record
                for record in records
                if self._normalize_text(
                    record.get(
                        field
                    )
                ).lower()
                == normalized
            ]

        if direct_dependency is not None:

            records = [
                record
                for record in records
                if record.get(
                    "direct_dependency"
                )
                is direct_dependency
            ]

        return records


    def by_package(
        self,
        package_name: str,
        *,
        ecosystem: Optional[str] = None,
    ) -> List[Dict[str, Any]]:

        return self.list(
            ecosystem=ecosystem,
            package_name=package_name,
        )


    def count(
        self,
    ) -> int:

        with self._lock:

            return len(
                self._data[
                    "components"
                ]
            )


    @staticmethod
    def _npm_package_name_from_path(
        package_path: str,
    ) -> str:

        normalized = str(
            package_path
        ).replace(
            "\\",
            "/",
        ).strip("/")

        marker = "node_modules/"

        if marker not in normalized:

            return normalized

        return normalized.rsplit(
            marker,
            1,
        )[-1]


    def ingest_npm_lockfile(
        self,
        lockfile_path: Path,
        *,
        package_json_path: Optional[Path] = None,
    ) -> int:

        lockfile_path = Path(
            lockfile_path
        )

        data = json.loads(
            lockfile_path.read_text(
                encoding="utf-8-sig"
            )
        )

        packages = (
            data.get(
                "packages"
            )
            or {}
        )

        direct_runtime = {}
        direct_development = {}
        direct_optional = {}

        if (
            package_json_path is not None
            and Path(
                package_json_path
            ).exists()
        ):

            package_data = json.loads(
                Path(
                    package_json_path
                ).read_text(
                    encoding="utf-8-sig"
                )
            )

            direct_runtime = (
                package_data.get(
                    "dependencies"
                )
                or {}
            )

            direct_development = (
                package_data.get(
                    "devDependencies"
                )
                or {}
            )

            direct_optional = (
                package_data.get(
                    "optionalDependencies"
                )
                or {}
            )

        count = 0

        for package_path, entry in (
            packages.items()
        ):

            if not package_path:
                continue

            package_name = (
                self._npm_package_name_from_path(
                    package_path
                )
            )

            if not package_name:
                continue

            resolved_version = (
                self._normalize_text(
                    entry.get(
                        "version"
                    )
                )
            )

            declared_version = ""

            direct_dependency = False
            development_dependency = bool(
                entry.get(
                    "dev"
                )
            )
            optional_dependency = bool(
                entry.get(
                    "optional"
                )
            )

            scope = "transitive"

            if package_name in direct_runtime:

                direct_dependency = True
                scope = "runtime"

                declared_version = (
                    self._normalize_text(
                        direct_runtime[
                            package_name
                        ]
                    )
                )

            if package_name in direct_development:

                direct_dependency = True
                development_dependency = True
                scope = "development"

                declared_version = (
                    self._normalize_text(
                        direct_development[
                            package_name
                        ]
                    )
                )

            if package_name in direct_optional:

                direct_dependency = True
                optional_dependency = True
                scope = "optional"

                declared_version = (
                    self._normalize_text(
                        direct_optional[
                            package_name
                        ]
                    )
                )

            if (
                not direct_dependency
                and optional_dependency
            ):

                scope = "optional"

            version_identity = (
                resolved_version
                or declared_version
                or "unknown"
            )

            security_id = (
                self.deterministic_id(
                    ecosystem="npm",
                    package_name=package_name,
                    version_identity=version_identity,
                    provenance=package_path,
                )
            )

            self.register(
                {
                    "security_open_source_id":
                        security_id,
                    "ecosystem":
                        "npm",
                    "package_name":
                        package_name,
                    "version_spec":
                        declared_version
                        or None,
                    "resolved_version":
                        resolved_version
                        or None,
                    "dependency_scope":
                        scope,
                    "direct_dependency":
                        direct_dependency,
                    "development_dependency":
                        development_dependency,
                    "optional_dependency":
                        optional_dependency,
                    "license":
                        entry.get(
                            "license"
                        ),
                    "manifest_path":
                        str(
                            lockfile_path
                        ).replace(
                            "\\",
                            "/",
                        ),
                    "source_authority":
                        "npm-package-lock",
                    "package_path":
                        package_path,
                },
                replace=True,
            )

            count += 1

        return count


    @staticmethod
    def _parse_python_requirement(
        requirement: str,
    ) -> Dict[str, Optional[str]]:

        text = str(
            requirement
        ).strip()

        match = re.match(
            r"^([A-Za-z0-9_.\-]+)"
            r"(.*)$",
            text,
        )

        if not match:

            raise ValueError(
                "unsupported Python requirement: "
                + text
            )

        package_name = (
            match.group(1)
        )

        version_spec = (
            match.group(2).strip()
            or None
        )

        resolved_version = None

        if (
            version_spec is not None
            and version_spec.startswith(
                "=="
            )
        ):

            exact = version_spec[2:].strip()

            if (
                exact
                and ","
                not in exact
            ):

                resolved_version = exact

        return {
            "package_name":
                package_name,
            "version_spec":
                version_spec,
            "resolved_version":
                resolved_version,
        }


    def ingest_python_requirements(
        self,
        requirements_path: Path,
    ) -> int:

        requirements_path = Path(
            requirements_path
        )

        lines = requirements_path.read_text(
            encoding="utf-8-sig"
        ).splitlines()

        count = 0

        for raw_line in lines:

            line = raw_line.strip()

            if not line:
                continue

            if line.startswith(
                "#"
            ):
                continue

            if line.startswith(
                "-"
            ):
                continue

            parsed = (
                self._parse_python_requirement(
                    line
                )
            )

            package_name = (
                parsed[
                    "package_name"
                ]
            )

            version_spec = (
                parsed[
                    "version_spec"
                ]
            )

            resolved_version = (
                parsed[
                    "resolved_version"
                ]
            )

            version_identity = (
                resolved_version
                or version_spec
                or "unversioned"
            )

            security_id = (
                self.deterministic_id(
                    ecosystem="pypi",
                    package_name=package_name,
                    version_identity=version_identity,
                    provenance=str(
                        requirements_path
                    ).replace(
                        "\\",
                        "/",
                    ),
                )
            )

            self.register(
                {
                    "security_open_source_id":
                        security_id,
                    "ecosystem":
                        "pypi",
                    "package_name":
                        package_name,
                    "version_spec":
                        version_spec,
                    "resolved_version":
                        resolved_version,
                    "dependency_scope":
                        "runtime",
                    "direct_dependency":
                        True,
                    "development_dependency":
                        False,
                    "optional_dependency":
                        False,
                    "license":
                        None,
                    "manifest_path":
                        str(
                            requirements_path
                        ).replace(
                            "\\",
                            "/",
                        ),
                    "source_authority":
                        "python-requirements",
                },
                replace=True,
            )

            count += 1

        return count


_default_inventory = None


def get_security_open_source_inventory():
    global _default_inventory

    if _default_inventory is None:

        _default_inventory = (
            SecurityOpenSourceInventory()
        )

    return _default_inventory
