from __future__ import annotations

import hashlib
import json

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any, Dict, List, Optional


class SecurityAssetOwnershipRegistry:

    ALLOWED_STATUSES = {
        "assigned",
        "under-review",
        "transfer-pending",
        "orphaned",
        "retired",
    }

    ACCOUNTABLE_REQUIRED_STATUSES = {
        "assigned",
        "under-review",
        "transfer-pending",
    }

    OPTIONAL_OWNER_FIELDS = {
        "business_owner_reference",
        "technical_owner_reference",
        "operational_owner_reference",
        "security_owner_reference",
        "cost_owner_reference",
        "data_owner_reference",
        "reviewer_reference",
    }

    def __init__(
        self,
        path: Optional[Path] = None,
    ) -> None:

        if path is None:

            path = (
                Path(__file__).with_name("data")
                / "security_asset_ownership.json"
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
        asset_type: str,
        source_asset_id: str,
    ) -> str:

        material = "|".join(
            [
                cls._text(
                    source_component
                ).lower(),
                cls._text(
                    asset_type
                ).lower(),
                cls._text(
                    source_asset_id
                ).upper(),
            ]
        )

        digest = hashlib.sha256(
            material.encode(
                "utf-8"
            )
        ).hexdigest()[:12].upper()

        return (
            "SEC-OWN-"
            + digest
        )


    def _empty(
        self,
    ) -> Dict[str, Any]:

        return {
            "schema_version":
                "1.0.0",
            "registry_name":
                "LinkCraftor Asset Ownership Assignment",
            "architecture_id":
                "platform-security-architecture",
            "component_id":
                "3.1.16",
            "authority_role":
                "security-wide-asset-ownership-authority",
            "source_asset_policy":
                "source-inventories-remain-authoritative",
            "authorization_policy":
                "ownership-does-not-grant-access",
            "assignments": {},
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
                "asset ownership root must be an object"
            )

        if not isinstance(
            data.get(
                "assignments"
            ),
            dict,
        ):

            raise ValueError(
                "asset ownership assignments "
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


    def register(
        self,
        record: Dict[str, Any],
        *,
        replace: bool = False,
    ) -> Dict[str, Any]:

        required = {
            "security_asset_ownership_id",
            "source_component",
            "asset_type",
            "source_asset_id",
            "ownership_status",
            "assignment_evidence",
            "assignment_date",
            "review_date",
        }

        missing = required - set(
            record
        )

        if missing:

            raise ValueError(
                "asset ownership assignment "
                "missing required fields: "
                + ", ".join(
                    sorted(missing)
                )
            )

        ownership_id = self._text(
            record[
                "security_asset_ownership_id"
            ]
        ).upper()

        if not ownership_id.startswith(
            "SEC-OWN-"
        ):

            raise ValueError(
                "invalid asset ownership ID"
            )

        source_component = self._text(
            record[
                "source_component"
            ]
        )

        asset_type = self._text(
            record[
                "asset_type"
            ]
        ).lower()

        source_asset_id = self._text(
            record[
                "source_asset_id"
            ]
        ).upper()

        status = self._text(
            record[
                "ownership_status"
            ]
        ).lower()

        assignment_evidence = self._text(
            record[
                "assignment_evidence"
            ]
        )

        assignment_date = self._text(
            record[
                "assignment_date"
            ]
        )

        review_date = self._text(
            record[
                "review_date"
            ]
        )

        if not source_component:

            raise ValueError(
                "source_component must not be empty"
            )

        if not asset_type:

            raise ValueError(
                "asset_type must not be empty"
            )

        if not source_asset_id:

            raise ValueError(
                "source_asset_id must not be empty"
            )

        if status not in self.ALLOWED_STATUSES:

            raise ValueError(
                "invalid ownership_status"
            )

        if not assignment_evidence:

            raise ValueError(
                "assignment_evidence must not be empty"
            )

        if not assignment_date:

            raise ValueError(
                "assignment_date must not be empty"
            )

        if not review_date:

            raise ValueError(
                "review_date must not be empty"
            )

        accountable = self._text(
            record.get(
                "accountable_owner_reference"
            )
        )

        if (
            status
            in self.ACCOUNTABLE_REQUIRED_STATUSES
            and not accountable
        ):

            raise ValueError(
                "accountable_owner_reference "
                "required for active ownership status"
            )

        expected_id = self.deterministic_id(
            source_component=
                source_component,
            asset_type=
                asset_type,
            source_asset_id=
                source_asset_id,
        )

        if ownership_id != expected_id:

            raise ValueError(
                "security_asset_ownership_id "
                "does not match canonical asset identity"
            )

        stored = deepcopy(
            record
        )

        stored[
            "security_asset_ownership_id"
        ] = ownership_id

        stored[
            "source_component"
        ] = source_component

        stored[
            "asset_type"
        ] = asset_type

        stored[
            "source_asset_id"
        ] = source_asset_id

        stored[
            "ownership_status"
        ] = status

        stored[
            "accountable_owner_reference"
        ] = (
            accountable
            or None
        )

        stored[
            "assignment_evidence"
        ] = assignment_evidence

        stored[
            "assignment_date"
        ] = assignment_date

        stored[
            "review_date"
        ] = review_date

        for field in self.OPTIONAL_OWNER_FIELDS:

            if field not in record:
                continue

            value = self._text(
                record.get(
                    field
                )
            )

            stored[
                field
            ] = (
                value
                or None
            )

        stored[
            "architecture_id"
        ] = (
            "platform-security-architecture"
        )

        stored[
            "component_id"
        ] = "3.1.16"

        now = self._now()

        with self._lock:

            existing = self._data[
                "assignments"
            ].get(
                ownership_id
            )

            if (
                existing is not None
                and not replace
            ):

                raise ValueError(
                    "asset ownership assignment "
                    "already exists: "
                    + ownership_id
                )

            if existing is not None:

                stored[
                    "first_recorded_at"
                ] = (
                    existing.get(
                        "first_recorded_at"
                    )
                    or now
                )

            if existing is None:

                stored[
                    "first_recorded_at"
                ] = now

            stored[
                "updated_at"
            ] = now

            self._data[
                "assignments"
            ][ownership_id] = stored

            self._save()

        return deepcopy(
            stored
        )


    def assign(
        self,
        *,
        source_component: str,
        asset_type: str,
        source_asset_id: str,
        accountable_owner_reference: str,
        assignment_evidence: str,
        assignment_date: str,
        review_date: str,
        ownership_status: str = "assigned",
        business_owner_reference: Optional[str] = None,
        technical_owner_reference: Optional[str] = None,
        operational_owner_reference: Optional[str] = None,
        security_owner_reference: Optional[str] = None,
        cost_owner_reference: Optional[str] = None,
        data_owner_reference: Optional[str] = None,
        reviewer_reference: Optional[str] = None,
        notes: Optional[str] = None,
        replace: bool = False,
    ) -> Dict[str, Any]:

        ownership_id = self.deterministic_id(
            source_component=
                source_component,
            asset_type=
                asset_type,
            source_asset_id=
                source_asset_id,
        )

        record = {
            "security_asset_ownership_id":
                ownership_id,
            "source_component":
                source_component,
            "asset_type":
                asset_type,
            "source_asset_id":
                source_asset_id,
            "accountable_owner_reference":
                accountable_owner_reference,
            "ownership_status":
                ownership_status,
            "assignment_evidence":
                assignment_evidence,
            "assignment_date":
                assignment_date,
            "review_date":
                review_date,
            "business_owner_reference":
                business_owner_reference,
            "technical_owner_reference":
                technical_owner_reference,
            "operational_owner_reference":
                operational_owner_reference,
            "security_owner_reference":
                security_owner_reference,
            "cost_owner_reference":
                cost_owner_reference,
            "data_owner_reference":
                data_owner_reference,
            "reviewer_reference":
                reviewer_reference,
            "notes":
                notes,
        }

        return self.register(
            record,
            replace=replace,
        )


    def mark_orphaned(
        self,
        *,
        source_component: str,
        asset_type: str,
        source_asset_id: str,
        assignment_evidence: str,
        assignment_date: str,
        review_date: str,
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:

        ownership_id = self.deterministic_id(
            source_component=
                source_component,
            asset_type=
                asset_type,
            source_asset_id=
                source_asset_id,
        )

        record = {
            "security_asset_ownership_id":
                ownership_id,
            "source_component":
                source_component,
            "asset_type":
                asset_type,
            "source_asset_id":
                source_asset_id,
            "accountable_owner_reference":
                None,
            "ownership_status":
                "orphaned",
            "assignment_evidence":
                assignment_evidence,
            "assignment_date":
                assignment_date,
            "review_date":
                review_date,
            "notes":
                notes,
        }

        return self.register(
            record,
            replace=True,
        )


    def get(
        self,
        security_asset_ownership_id: str,
    ) -> Dict[str, Any]:

        normalized = self._text(
            security_asset_ownership_id
        ).upper()

        with self._lock:

            if normalized not in self._data[
                "assignments"
            ]:

                raise KeyError(
                    "asset ownership assignment "
                    "not found: "
                    + normalized
                )

            return deepcopy(
                self._data[
                    "assignments"
                ][normalized]
            )


    def by_asset(
        self,
        *,
        source_component: str,
        asset_type: str,
        source_asset_id: str,
    ) -> Dict[str, Any]:

        ownership_id = self.deterministic_id(
            source_component=
                source_component,
            asset_type=
                asset_type,
            source_asset_id=
                source_asset_id,
        )

        return self.get(
            ownership_id
        )


    def list(
        self,
        *,
        source_component: Optional[str] = None,
        asset_type: Optional[str] = None,
        source_asset_id: Optional[str] = None,
        accountable_owner_reference: Optional[str] = None,
        ownership_status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:

        with self._lock:

            records = deepcopy(
                list(
                    self._data[
                        "assignments"
                    ].values()
                )
            )

        filters = {
            "source_component":
                source_component,
            "asset_type":
                asset_type,
            "source_asset_id":
                source_asset_id,
            "accountable_owner_reference":
                accountable_owner_reference,
            "ownership_status":
                ownership_status,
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


    def orphaned(
        self,
    ) -> List[Dict[str, Any]]:

        return self.list(
            ownership_status=
                "orphaned"
        )


    def count(
        self,
    ) -> int:

        with self._lock:

            return len(
                self._data[
                    "assignments"
                ]
            )


_default_registry = None


def get_security_asset_ownership_registry():
    global _default_registry

    if _default_registry is None:

        _default_registry = (
            SecurityAssetOwnershipRegistry()
        )

    return _default_registry
