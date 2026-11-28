from __future__ import annotations

import hashlib
import json

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any, Dict, List, Optional


class SecurityInternetExposedAssetDiscovery:

    ALLOWED_STATUSES = {
        "observed",
        "confirmed",
        "stale",
        "remediated",
        "false-positive",
        "unknown",
    }

    EXPLICIT_SOURCE_COMPONENTS = {
        "3.1.4",
        "3.1.5",
        "3.1.9",
    }

    def __init__(
        self,
        path: Optional[Path] = None,
    ) -> None:

        if path is None:

            path = (
                Path(__file__).with_name("data")
                / "security_internet_exposed_assets.json"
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
    def _text(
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
        source_component: str,
        source_asset_id: str,
        evidence_type: str,
        evidence_value: str,
    ) -> str:

        material = "|".join(
            [
                cls._text(
                    source_component
                ).lower(),
                cls._text(
                    source_asset_id
                ).upper(),
                cls._text(
                    evidence_type
                ).lower(),
                cls._text(
                    evidence_value
                ).lower(),
            ]
        )

        digest = hashlib.sha256(
            material.encode(
                "utf-8"
            )
        ).hexdigest()[:12].upper()

        return (
            "SEC-EXP-"
            + digest
        )


    def _empty(
        self,
    ) -> Dict[str, Any]:

        return {
            "schema_version":
                "1.0.0",
            "registry_name":
                "LinkCraftor Internet-Exposed Asset Discovery",
            "architecture_id":
                "platform-security-architecture",
            "component_id":
                "3.1.13",
            "discovery_role":
                "evidence-driven-exposure-correlation",
            "classification_policy":
                "explicit-evidence-fail-closed",
            "observations": {},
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
                "internet exposure discovery "
                "root must be an object"
            )

        if not isinstance(
            data.get(
                "observations"
            ),
            dict,
        ):

            raise ValueError(
                "internet exposure observations "
                "must be an object"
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


    def register_observation(
        self,
        record: Dict[str, Any],
        *,
        replace: bool = False,
    ) -> Dict[str, Any]:

        required = {
            "security_exposure_id",
            "source_component",
            "source_asset_id",
            "asset_type",
            "environment",
            "evidence_type",
            "evidence_value",
            "discovery_status",
        }

        missing = (
            required
            - set(record)
        )

        if missing:

            raise ValueError(
                "exposure observation missing "
                "required fields: "
                + ", ".join(
                    sorted(missing)
                )
            )

        security_id = self._text(
            record[
                "security_exposure_id"
            ]
        ).upper()

        if not security_id.startswith(
            "SEC-EXP-"
        ):

            raise ValueError(
                "security_exposure_id must "
                "start with SEC-EXP-"
            )

        source_component = self._text(
            record[
                "source_component"
            ]
        )

        source_asset_id = self._text(
            record[
                "source_asset_id"
            ]
        ).upper()

        asset_type = self._text(
            record[
                "asset_type"
            ]
        ).lower()

        environment = self._text(
            record[
                "environment"
            ]
        ).lower()

        evidence_type = self._text(
            record[
                "evidence_type"
            ]
        ).lower()

        evidence_value = self._text(
            record[
                "evidence_value"
            ]
        )

        status = self._text(
            record[
                "discovery_status"
            ]
        ).lower()

        if status not in (
            self.ALLOWED_STATUSES
        ):

            raise ValueError(
                "invalid discovery_status"
            )

        if not source_asset_id:

            raise ValueError(
                "source_asset_id must not be empty"
            )

        if not evidence_type:

            raise ValueError(
                "evidence_type must not be empty"
            )

        if not evidence_value:

            raise ValueError(
                "evidence_value must not be empty"
            )

        stored = deepcopy(
            record
        )

        stored[
            "security_exposure_id"
        ] = security_id

        stored[
            "source_component"
        ] = source_component

        stored[
            "source_asset_id"
        ] = source_asset_id

        stored[
            "asset_type"
        ] = asset_type

        stored[
            "environment"
        ] = environment

        stored[
            "evidence_type"
        ] = evidence_type

        stored[
            "evidence_value"
        ] = evidence_value

        stored[
            "discovery_status"
        ] = status

        stored[
            "architecture_id"
        ] = (
            "platform-security-architecture"
        )

        stored[
            "component_id"
        ] = "3.1.13"

        now = self._now()

        with self._lock:

            existing = self._data[
                "observations"
            ].get(
                security_id
            )

            if (
                existing is not None
                and not replace
            ):

                raise ValueError(
                    "exposure observation "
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
                "observations"
            ][security_id] = stored

            self._save()

        return deepcopy(
            stored
        )


    def _register_explicit(
        self,
        *,
        source_component: str,
        source_asset_id: str,
        asset_type: str,
        environment: str,
        evidence_type: str,
        evidence_value: str,
        hostname: Optional[str] = None,
        endpoint: Optional[str] = None,
    ) -> Dict[str, Any]:

        security_id = (
            self.deterministic_id(
                source_component=
                    source_component,
                source_asset_id=
                    source_asset_id,
                evidence_type=
                    evidence_type,
                evidence_value=
                    evidence_value,
            )
        )

        record = {
            "security_exposure_id":
                security_id,
            "source_component":
                source_component,
            "source_asset_id":
                source_asset_id,
            "asset_type":
                asset_type,
            "environment":
                environment,
            "evidence_type":
                evidence_type,
            "evidence_value":
                evidence_value,
            "discovery_status":
                "observed",
        }

        if hostname:

            record[
                "hostname"
            ] = hostname

        if endpoint:

            record[
                "endpoint"
            ] = endpoint

        return self.register_observation(
            record,
            replace=True,
        )


    def ingest_applications(
        self,
        applications: List[Dict[str, Any]],
    ) -> int:

        count = 0

        for record in applications:

            if record.get(
                "internet_exposed"
            ) is not True:

                continue

            source_asset_id = self._text(
                record.get(
                    "application_id"
                )
            )

            if not source_asset_id:
                continue

            self._register_explicit(
                source_component="3.1.4",
                source_asset_id=
                    source_asset_id,
                asset_type="application",
                environment=self._text(
                    record.get(
                        "environment"
                    )
                    or "unknown"
                ),
                evidence_type=
                    "application-internet-exposed-flag",
                evidence_value=
                    "internet_exposed=true",
                hostname=self._text(
                    record.get(
                        "hostname"
                    )
                )
                or None,
                endpoint=self._text(
                    record.get(
                        "endpoint"
                    )
                )
                or None,
            )

            count += 1

        return count


    def ingest_services(
        self,
        services: List[Dict[str, Any]],
    ) -> int:

        count = 0

        for record in services:

            if record.get(
                "internet_exposed"
            ) is not True:

                continue

            source_asset_id = self._text(
                record.get(
                    "security_service_id"
                )
            )

            if not source_asset_id:
                continue

            self._register_explicit(
                source_component="3.1.5",
                source_asset_id=
                    source_asset_id,
                asset_type="service",
                environment=self._text(
                    record.get(
                        "environment"
                    )
                    or "unknown"
                ),
                evidence_type=
                    "service-internet-exposed-flag",
                evidence_value=
                    "internet_exposed=true",
                hostname=self._text(
                    record.get(
                        "hostname"
                    )
                )
                or None,
                endpoint=self._text(
                    record.get(
                        "endpoint"
                    )
                )
                or None,
            )

            count += 1

        return count


    def ingest_domains(
        self,
        domains: List[Dict[str, Any]],
    ) -> int:

        count = 0

        for record in domains:

            exposure = self._text(
                record.get(
                    "exposure"
                )
            ).lower()

            if exposure != (
                "internet-exposed"
            ):

                continue

            source_asset_id = self._text(
                record.get(
                    "security_domain_id"
                )
            )

            if not source_asset_id:
                continue

            hostname = self._text(
                record.get(
                    "hostname"
                )
            )

            self._register_explicit(
                source_component="3.1.9",
                source_asset_id=
                    source_asset_id,
                asset_type="domain",
                environment=self._text(
                    record.get(
                        "environment"
                    )
                    or "unknown"
                ),
                evidence_type=
                    "domain-exposure-classification",
                evidence_value=
                    "internet-exposed",
                hostname=
                    hostname
                    or None,
            )

            count += 1

        return count


    def discover_from_current_inventories(
        self,
    ) -> Dict[str, int]:

        from backend.server.architecture_registry.security_application_registry import (
            get_security_application_registry,
        )

        from backend.server.architecture_registry.security_service_inventory_bridge import (
            get_security_service_inventory_bridge,
        )

        from backend.server.architecture_registry.security_domain_inventory_bridge import (
            get_security_domain_inventory_bridge,
        )

        applications = (
            get_security_application_registry()
        )

        services = (
            get_security_service_inventory_bridge()
        )

        domains = (
            get_security_domain_inventory_bridge()
        )

        application_records = (
            applications.list()
        )

        service_records = (
            services.list()
        )

        domain_records = (
            domains.list()
        )

        return {
            "applications":
                self.ingest_applications(
                    application_records
                ),
            "services":
                self.ingest_services(
                    service_records
                ),
            "domains":
                self.ingest_domains(
                    domain_records
                ),
        }


    def get(
        self,
        security_exposure_id: str,
    ) -> Dict[str, Any]:

        normalized = self._text(
            security_exposure_id
        ).upper()

        with self._lock:

            if normalized not in (
                self._data[
                    "observations"
                ]
            ):

                raise KeyError(
                    "exposure observation "
                    "not found: "
                    + normalized
                )

            return deepcopy(
                self._data[
                    "observations"
                ][normalized]
            )


    def list(
        self,
        *,
        source_component: Optional[str] = None,
        source_asset_id: Optional[str] = None,
        asset_type: Optional[str] = None,
        environment: Optional[str] = None,
        discovery_status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:

        with self._lock:

            records = deepcopy(
                list(
                    self._data[
                        "observations"
                    ].values()
                )
            )

        filters = {
            "source_component":
                source_component,
            "source_asset_id":
                source_asset_id,
            "asset_type":
                asset_type,
            "environment":
                environment,
            "discovery_status":
                discovery_status,
        }

        for field, value in (
            filters.items()
        ):

            if value is None:
                continue

            normalized = self._text(
                value
            ).lower()

            records = [
                record
                for record in records
                if self._text(
                    record.get(
                        field
                    )
                ).lower()
                == normalized
            ]

        return records


    def count(
        self,
    ) -> int:

        with self._lock:

            return len(
                self._data[
                    "observations"
                ]
            )


_default_discovery = None


def get_security_internet_exposed_asset_discovery():
    global _default_discovery

    if _default_discovery is None:

        _default_discovery = (
            SecurityInternetExposedAssetDiscovery()
        )

    return _default_discovery
