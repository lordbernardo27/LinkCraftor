from __future__ import annotations

import hashlib
import json

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any, Dict, List, Optional


class SecurityAssetCriticalityRegistry:

    ALLOWED_LEVELS = {
        "low",
        "medium",
        "high",
        "critical",
        "unclassified",
    }

    ALLOWED_STATUSES = {
        "classified",
        "under-review",
        "exception",
        "unclassified",
        "retired",
    }

    CLASSIFIED_STATUSES = {
        "classified",
        "under-review",
        "exception",
    }

    CLASSIFIED_LEVELS = {
        "low",
        "medium",
        "high",
        "critical",
    }

    IMPACT_FIELDS = {
        "confidentiality_impact",
        "integrity_impact",
        "availability_impact",
        "business_impact",
        "operational_impact",
    }

    def __init__(
        self,
        path: Optional[Path] = None,
    ) -> None:

        if path is None:

            path = (
                Path(__file__).with_name("data")
                / "security_asset_criticality.json"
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
            "SEC-CRIT-"
            + digest
        )


    def _empty(
        self,
    ) -> Dict[str, Any]:

        return {
            "schema_version":
                "1.0.0",
            "registry_name":
                "LinkCraftor Asset Criticality Classification",
            "architecture_id":
                "platform-security-architecture",
            "component_id":
                "3.1.17",
            "authority_role":
                "security-wide-asset-criticality-authority",
            "source_asset_policy":
                "source-inventories-remain-authoritative",
            "risk_boundary":
                "asset-criticality-is-not-risk-severity",
            "missing_assessment_policy":
                "unclassified-never-default-low",
            "classifications": {},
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
                "asset criticality root must be an object"
            )

        if not isinstance(
            data.get(
                "classifications"
            ),
            dict,
        ):

            raise ValueError(
                "asset criticality classifications "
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
    def _validate_impact(
        field: str,
        value: Any,
    ) -> Optional[int]:

        if value is None:
            return None

        if isinstance(
            value,
            bool,
        ):

            raise ValueError(
                field
                + " must be an integer from 1 to 5"
            )

        try:

            integer = int(
                value
            )

        except (
            TypeError,
            ValueError,
        ):

            raise ValueError(
                field
                + " must be an integer from 1 to 5"
            )

        if str(integer) != str(value).strip():

            if not isinstance(
                value,
                int,
            ):

                raise ValueError(
                    field
                    + " must be an integer from 1 to 5"
                )

        if integer < 1 or integer > 5:

            raise ValueError(
                field
                + " must be between 1 and 5"
            )

        return integer


    def register(
        self,
        record: Dict[str, Any],
        *,
        replace: bool = False,
    ) -> Dict[str, Any]:

        required = {
            "security_asset_criticality_id",
            "source_component",
            "asset_type",
            "source_asset_id",
            "criticality_level",
            "classification_status",
            "classification_basis",
            "classification_date",
            "review_date",
        }

        missing = required - set(
            record
        )

        if missing:

            raise ValueError(
                "asset criticality classification "
                "missing required fields: "
                + ", ".join(
                    sorted(missing)
                )
            )

        classification_id = self._text(
            record[
                "security_asset_criticality_id"
            ]
        ).upper()

        if not classification_id.startswith(
            "SEC-CRIT-"
        ):

            raise ValueError(
                "invalid asset criticality ID"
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

        level = self._text(
            record[
                "criticality_level"
            ]
        ).lower()

        status = self._text(
            record[
                "classification_status"
            ]
        ).lower()

        basis = self._text(
            record[
                "classification_basis"
            ]
        )

        classification_date = self._text(
            record[
                "classification_date"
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

        if level not in self.ALLOWED_LEVELS:

            raise ValueError(
                "invalid criticality_level"
            )

        if status not in self.ALLOWED_STATUSES:

            raise ValueError(
                "invalid classification_status"
            )

        if (
            status in self.CLASSIFIED_STATUSES
            and level not in self.CLASSIFIED_LEVELS
        ):

            raise ValueError(
                "classified asset must use low, medium, "
                "high, or critical"
            )

        if (
            status == "unclassified"
            and level != "unclassified"
        ):

            raise ValueError(
                "unclassified status requires "
                "unclassified criticality_level"
            )

        if (
            level == "unclassified"
            and status != "unclassified"
        ):

            raise ValueError(
                "unclassified criticality_level requires "
                "unclassified status"
            )

        if not basis:

            raise ValueError(
                "classification_basis must not be empty"
            )

        if not classification_date:

            raise ValueError(
                "classification_date must not be empty"
            )

        if not review_date:

            raise ValueError(
                "review_date must not be empty"
            )

        expected_id = self.deterministic_id(
            source_component=
                source_component,
            asset_type=
                asset_type,
            source_asset_id=
                source_asset_id,
        )

        if classification_id != expected_id:

            raise ValueError(
                "security_asset_criticality_id "
                "does not match canonical asset identity"
            )

        stored = deepcopy(
            record
        )

        stored[
            "security_asset_criticality_id"
        ] = classification_id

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
            "criticality_level"
        ] = level

        stored[
            "classification_status"
        ] = status

        stored[
            "classification_basis"
        ] = basis

        stored[
            "classification_date"
        ] = classification_date

        stored[
            "review_date"
        ] = review_date

        for field in self.IMPACT_FIELDS:

            stored[
                field
            ] = self._validate_impact(
                field,
                record.get(
                    field
                ),
            )

        reviewer = self._text(
            record.get(
                "reviewer_reference"
            )
        )

        stored[
            "reviewer_reference"
        ] = (
            reviewer
            or None
        )

        stored[
            "architecture_id"
        ] = (
            "platform-security-architecture"
        )

        stored[
            "component_id"
        ] = "3.1.17"

        now = self._now()

        with self._lock:

            existing = self._data[
                "classifications"
            ].get(
                classification_id
            )

            if (
                existing is not None
                and not replace
            ):

                raise ValueError(
                    "asset criticality classification "
                    "already exists: "
                    + classification_id
                )

            if existing is not None:

                stored[
                    "first_classified_at"
                ] = (
                    existing.get(
                        "first_classified_at"
                    )
                    or now
                )

            if existing is None:

                stored[
                    "first_classified_at"
                ] = now

            stored[
                "updated_at"
            ] = now

            self._data[
                "classifications"
            ][classification_id] = stored

            self._save()

        return deepcopy(
            stored
        )


    def classify(
        self,
        *,
        source_component: str,
        asset_type: str,
        source_asset_id: str,
        criticality_level: str,
        classification_basis: str,
        classification_date: str,
        review_date: str,
        classification_status: str = "classified",
        confidentiality_impact: Optional[int] = None,
        integrity_impact: Optional[int] = None,
        availability_impact: Optional[int] = None,
        business_impact: Optional[int] = None,
        operational_impact: Optional[int] = None,
        reviewer_reference: Optional[str] = None,
        notes: Optional[str] = None,
        replace: bool = False,
    ) -> Dict[str, Any]:

        classification_id = self.deterministic_id(
            source_component=
                source_component,
            asset_type=
                asset_type,
            source_asset_id=
                source_asset_id,
        )

        record = {
            "security_asset_criticality_id":
                classification_id,
            "source_component":
                source_component,
            "asset_type":
                asset_type,
            "source_asset_id":
                source_asset_id,
            "criticality_level":
                criticality_level,
            "classification_status":
                classification_status,
            "classification_basis":
                classification_basis,
            "classification_date":
                classification_date,
            "review_date":
                review_date,
            "confidentiality_impact":
                confidentiality_impact,
            "integrity_impact":
                integrity_impact,
            "availability_impact":
                availability_impact,
            "business_impact":
                business_impact,
            "operational_impact":
                operational_impact,
            "reviewer_reference":
                reviewer_reference,
            "notes":
                notes,
        }

        return self.register(
            record,
            replace=replace,
        )


    def mark_unclassified(
        self,
        *,
        source_component: str,
        asset_type: str,
        source_asset_id: str,
        classification_basis: str,
        classification_date: str,
        review_date: str,
        reviewer_reference: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:

        return self.classify(
            source_component=
                source_component,
            asset_type=
                asset_type,
            source_asset_id=
                source_asset_id,
            criticality_level=
                "unclassified",
            classification_basis=
                classification_basis,
            classification_date=
                classification_date,
            review_date=
                review_date,
            classification_status=
                "unclassified",
            reviewer_reference=
                reviewer_reference,
            notes=
                notes,
            replace=True,
        )


    def get(
        self,
        security_asset_criticality_id: str,
    ) -> Dict[str, Any]:

        normalized = self._text(
            security_asset_criticality_id
        ).upper()

        with self._lock:

            if normalized not in self._data[
                "classifications"
            ]:

                raise KeyError(
                    "asset criticality classification "
                    "not found: "
                    + normalized
                )

            return deepcopy(
                self._data[
                    "classifications"
                ][normalized]
            )


    def by_asset(
        self,
        *,
        source_component: str,
        asset_type: str,
        source_asset_id: str,
    ) -> Dict[str, Any]:

        classification_id = self.deterministic_id(
            source_component=
                source_component,
            asset_type=
                asset_type,
            source_asset_id=
                source_asset_id,
        )

        return self.get(
            classification_id
        )


    def list(
        self,
        *,
        source_component: Optional[str] = None,
        asset_type: Optional[str] = None,
        source_asset_id: Optional[str] = None,
        criticality_level: Optional[str] = None,
        classification_status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:

        with self._lock:

            records = deepcopy(
                list(
                    self._data[
                        "classifications"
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
            "criticality_level":
                criticality_level,
            "classification_status":
                classification_status,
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


    def critical_assets(
        self,
    ) -> List[Dict[str, Any]]:

        return self.list(
            criticality_level=
                "critical"
        )


    def high_or_critical_assets(
        self,
    ) -> List[Dict[str, Any]]:

        with self._lock:

            records = deepcopy(
                list(
                    self._data[
                        "classifications"
                    ].values()
                )
            )

        return [
            record
            for record
            in records
            if record.get(
                "criticality_level"
            )
            in {
                "high",
                "critical",
            }
        ]


    def unclassified_assets(
        self,
    ) -> List[Dict[str, Any]]:

        return self.list(
            classification_status=
                "unclassified"
        )


    def count(
        self,
    ) -> int:

        with self._lock:

            return len(
                self._data[
                    "classifications"
                ]
            )


_default_registry = None


def get_security_asset_criticality_registry():
    global _default_registry

    if _default_registry is None:

        _default_registry = (
            SecurityAssetCriticalityRegistry()
        )

    return _default_registry
