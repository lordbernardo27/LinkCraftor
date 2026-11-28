from __future__ import annotations

import hashlib
import json

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any, Dict, List, Optional


class SecurityShadowInfrastructureDetection:

    ALLOWED_STATUSES = {
        "detected",
        "confirmed",
        "under-review",
        "authorized-exception",
        "reconciled",
        "false-positive",
        "retired",
    }

    def __init__(
        self,
        path: Optional[Path] = None,
    ) -> None:

        if path is None:

            path = (
                Path(__file__).with_name("data")
                / "security_shadow_infrastructure.json"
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
        provider: str,
        provider_resource_id: str,
        provider_resource_type: str,
        account_id: str = "",
        region: str = "",
    ) -> str:

        material = "|".join(
            [
                cls._text(provider).lower(),
                cls._text(provider_resource_id).lower(),
                cls._text(provider_resource_type).lower(),
                cls._text(account_id).lower(),
                cls._text(region).lower(),
            ]
        )

        digest = hashlib.sha256(
            material.encode(
                "utf-8"
            )
        ).hexdigest()[:12].upper()

        return (
            "SEC-SHADOW-INFRA-"
            + digest
        )


    def _empty(
        self,
    ) -> Dict[str, Any]:

        return {
            "schema_version":
                "1.0.0",
            "registry_name":
                "LinkCraftor Shadow Infrastructure Detection",
            "architecture_id":
                "platform-security-architecture",
            "component_id":
                "3.1.14",
            "detection_role":
                "observed-vs-canonical-infrastructure-reconciliation",
            "canonical_authority":
                "3.1.3-cloud-resource-inventory",
            "execution_boundary":
                "no-cloud-or-terraform-execution",
            "findings": {},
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
                "shadow infrastructure root "
                "must be an object"
            )

        if not isinstance(
            data.get(
                "findings"
            ),
            dict,
        ):

            raise ValueError(
                "shadow infrastructure findings "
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

        temporary = self.path.with_suffix(
            self.path.suffix
            + ".tmp"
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


    @staticmethod
    def _canonical_provider_resource_id(
        record: Dict[str, Any],
    ) -> str:

        candidates = [
            "provider_resource_id",
            "resource_id",
            "resource_arn",
            "arn",
            "external_resource_id",
        ]

        for key in candidates:

            value = str(
                record.get(key)
                or ""
            ).strip()

            if value:
                return value

        return ""


    @classmethod
    def _canonical_key(
        cls,
        record: Dict[str, Any],
    ) -> tuple:

        return (
            cls._text(
                record.get(
                    "provider"
                )
            ).lower(),
            cls._canonical_provider_resource_id(
                record
            ).lower(),
            cls._text(
                record.get(
                    "provider_resource_type"
                )
            ).lower(),
        )


    @classmethod
    def _observed_key(
        cls,
        record: Dict[str, Any],
    ) -> tuple:

        return (
            cls._text(
                record.get(
                    "provider"
                )
            ).lower(),
            cls._text(
                record.get(
                    "provider_resource_id"
                )
            ).lower(),
            cls._text(
                record.get(
                    "provider_resource_type"
                )
            ).lower(),
        )


    def register_finding(
        self,
        record: Dict[str, Any],
        *,
        replace: bool = False,
    ) -> Dict[str, Any]:

        required = {
            "security_shadow_infrastructure_id",
            "provider",
            "provider_resource_id",
            "provider_resource_type",
            "finding_status",
            "evidence_source",
        }

        missing = required - set(
            record
        )

        if missing:

            raise ValueError(
                "shadow infrastructure finding "
                "missing required fields: "
                + ", ".join(
                    sorted(missing)
                )
            )

        finding_id = self._text(
            record[
                "security_shadow_infrastructure_id"
            ]
        ).upper()

        if not finding_id.startswith(
            "SEC-SHADOW-INFRA-"
        ):

            raise ValueError(
                "invalid shadow infrastructure ID"
            )

        status = self._text(
            record[
                "finding_status"
            ]
        ).lower()

        if status not in self.ALLOWED_STATUSES:

            raise ValueError(
                "invalid finding_status"
            )

        provider = self._text(
            record[
                "provider"
            ]
        ).lower()

        provider_resource_id = self._text(
            record[
                "provider_resource_id"
            ]
        )

        provider_resource_type = self._text(
            record[
                "provider_resource_type"
            ]
        )

        evidence_source = self._text(
            record[
                "evidence_source"
            ]
        )

        if not provider:
            raise ValueError(
                "provider must not be empty"
            )

        if not provider_resource_id:
            raise ValueError(
                "provider_resource_id must not be empty"
            )

        if not provider_resource_type:
            raise ValueError(
                "provider_resource_type must not be empty"
            )

        if not evidence_source:
            raise ValueError(
                "evidence_source must not be empty"
            )

        stored = deepcopy(
            record
        )

        stored[
            "security_shadow_infrastructure_id"
        ] = finding_id

        stored[
            "provider"
        ] = provider

        stored[
            "provider_resource_id"
        ] = provider_resource_id

        stored[
            "provider_resource_type"
        ] = provider_resource_type

        stored[
            "finding_status"
        ] = status

        stored[
            "evidence_source"
        ] = evidence_source

        stored[
            "architecture_id"
        ] = (
            "platform-security-architecture"
        )

        stored[
            "component_id"
        ] = "3.1.14"

        now = self._now()

        with self._lock:

            existing = self._data[
                "findings"
            ].get(
                finding_id
            )

            if (
                existing is not None
                and not replace
            ):

                raise ValueError(
                    "shadow infrastructure finding "
                    "already exists: "
                    + finding_id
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
                ] = now

            stored[
                "last_seen_at"
            ] = now

            self._data[
                "findings"
            ][finding_id] = stored

            self._save()

        return deepcopy(
            stored
        )


    def reconcile(
        self,
        *,
        observed_resources: List[Dict[str, Any]],
        canonical_resources: List[Dict[str, Any]],
        evidence_source: str,
    ) -> Dict[str, Any]:

        canonical_keys = {
            self._canonical_key(record)
            for record
            in canonical_resources
            if all(
                self._canonical_key(record)
            )
        }

        known = []
        shadow = []
        incomplete = []

        for observed in observed_resources:

            key = self._observed_key(
                observed
            )

            if not all(key):

                incomplete.append(
                    deepcopy(
                        observed
                    )
                )

                continue

            if key in canonical_keys:

                known.append(
                    deepcopy(
                        observed
                    )
                )

                continue

            provider = key[0]

            provider_resource_id = self._text(
                observed.get(
                    "provider_resource_id"
                )
            )

            provider_resource_type = self._text(
                observed.get(
                    "provider_resource_type"
                )
            )

            account_id = self._text(
                observed.get(
                    "account_id"
                )
            )

            region = self._text(
                observed.get(
                    "region"
                )
            )

            finding_id = self.deterministic_id(
                provider=provider,
                provider_resource_id=
                    provider_resource_id,
                provider_resource_type=
                    provider_resource_type,
                account_id=account_id,
                region=region,
            )

            finding = {
                "security_shadow_infrastructure_id":
                    finding_id,
                "provider":
                    provider,
                "provider_resource_id":
                    provider_resource_id,
                "provider_resource_type":
                    provider_resource_type,
                "environment":
                    self._text(
                        observed.get(
                            "environment"
                        )
                    )
                    or "unknown",
                "account_id":
                    account_id
                    or None,
                "region":
                    region
                    or None,
                "finding_status":
                    "detected",
                "evidence_source":
                    self._text(
                        evidence_source
                    ),
                "observed_resource":
                    deepcopy(
                        observed
                    ),
            }

            stored = self.register_finding(
                finding,
                replace=True,
            )

            shadow.append(
                stored
            )

        return {
            "known":
                known,
            "shadow":
                shadow,
            "incomplete":
                incomplete,
        }


    def reconcile_against_current_cloud_inventory(
        self,
        *,
        observed_resources: List[Dict[str, Any]],
        evidence_source: str,
    ) -> Dict[str, Any]:

        from backend.server.architecture_registry.security_cloud_resource_registry import (
            get_security_cloud_resource_registry,
        )

        registry = (
            get_security_cloud_resource_registry()
        )

        canonical = registry.list()

        return self.reconcile(
            observed_resources=
                observed_resources,
            canonical_resources=
                canonical,
            evidence_source=
                evidence_source,
        )


    def get(
        self,
        security_shadow_infrastructure_id: str,
    ) -> Dict[str, Any]:

        normalized = self._text(
            security_shadow_infrastructure_id
        ).upper()

        with self._lock:

            if normalized not in self._data[
                "findings"
            ]:

                raise KeyError(
                    "shadow infrastructure finding "
                    "not found: "
                    + normalized
                )

            return deepcopy(
                self._data[
                    "findings"
                ][normalized]
            )


    def list(
        self,
        *,
        provider: Optional[str] = None,
        environment: Optional[str] = None,
        finding_status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:

        with self._lock:

            records = deepcopy(
                list(
                    self._data[
                        "findings"
                    ].values()
                )
            )

        filters = {
            "provider":
                provider,
            "environment":
                environment,
            "finding_status":
                finding_status,
        }

        for field, value in filters.items():

            if value is None:
                continue

            normalized = self._text(
                value
            ).lower()

            records = [
                record
                for record
                in records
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
                    "findings"
                ]
            )


_default_detection = None


def get_security_shadow_infrastructure_detection():
    global _default_detection

    if _default_detection is None:

        _default_detection = (
            SecurityShadowInfrastructureDetection()
        )

    return _default_detection
