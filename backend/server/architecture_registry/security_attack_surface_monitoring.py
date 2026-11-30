from __future__ import annotations

import hashlib
import json

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any, Dict, List, Mapping, Optional, Tuple


class SecurityAttackSurfaceMonitoring:

    ALLOWED_EVENT_STATUSES = {
        "detected",
        "acknowledged",
        "resolved",
        "false-positive",
    }

    CHANGE_TYPES = {
        "added",
        "changed",
        "removed",
    }

    DEFAULT_SOURCES = {
        "internet_exposed": (
            "security_internet_exposed_assets.json",
            "observations",
        ),
        "shadow_infrastructure": (
            "security_shadow_infrastructure.json",
            "findings",
        ),
        "shadow_apis": (
            "security_shadow_apis.json",
            "findings",
        ),
        "ownership": (
            "security_asset_ownership.json",
            "assignments",
        ),
        "criticality": (
            "security_asset_criticality.json",
            "classifications",
        ),
    }

    def __init__(
        self,
        path: Optional[Path] = None,
        *,
        source_directory: Optional[Path] = None,
    ) -> None:

        base = Path(__file__).with_name(
            "data"
        )

        if path is None:

            path = (
                base
                / "security_attack_surface_monitoring.json"
            )

        if source_directory is None:

            source_directory = base

        self.path = Path(path)
        self.source_directory = Path(
            source_directory
        )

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


    @staticmethod
    def _canonical_json(
        value: Any,
    ) -> str:

        return json.dumps(
            value,
            sort_keys=True,
            separators=(
                ",",
                ":",
            ),
            ensure_ascii=False,
        )


    @classmethod
    def fingerprint(
        cls,
        value: Any,
    ) -> str:

        material = cls._canonical_json(
            value
        )

        return hashlib.sha256(
            material.encode(
                "utf-8"
            )
        ).hexdigest().upper()


    @classmethod
    def event_id(
        cls,
        *,
        source_name: str,
        object_id: str,
        change_type: str,
        previous_fingerprint: Optional[str],
        current_fingerprint: Optional[str],
    ) -> str:

        material = "|".join(
            [
                cls._text(
                    source_name
                ).lower(),
                cls._text(
                    object_id
                ),
                cls._text(
                    change_type
                ).lower(),
                cls._text(
                    previous_fingerprint
                ).upper(),
                cls._text(
                    current_fingerprint
                ).upper(),
            ]
        )

        digest = hashlib.sha256(
            material.encode(
                "utf-8"
            )
        ).hexdigest()[:12].upper()

        return (
            "SEC-ASM-"
            + digest
        )


    @classmethod
    def run_id(
        cls,
        snapshot: Mapping[str, Any],
    ) -> str:

        digest = hashlib.sha256(
            cls._canonical_json(
                snapshot
            ).encode(
                "utf-8"
            )
        ).hexdigest()[:12].upper()

        return (
            "SEC-ASMRUN-"
            + digest
        )


    def _empty(
        self,
    ) -> Dict[str, Any]:

        return {
            "schema_version":
                "1.0.0",
            "registry_name":
                "LinkCraftor Attack-Surface Monitoring",
            "architecture_id":
                "platform-security-architecture",
            "component_id":
                "3.1.18",
            "monitoring_role":
                "deterministic-snapshot-delta-monitor",
            "source_policy":
                "source-stores-remain-authoritative",
            "mutation_policy":
                "read-only-source-monitoring",
            "execution_boundary":
                "on-demand-deterministic-monitor-no-internal-scheduler",
            "remediation_boundary":
                "monitor-detects-remediation-deferred-to-3.1.19",
            "latest_snapshot": {
                "initialized":
                    False,
                "sources":
                    {},
            },
            "latest_run":
                None,
            "events":
                {},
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
                "attack-surface monitoring root "
                "must be an object"
            )

        if not isinstance(
            data.get(
                "events"
            ),
            dict,
        ):

            raise ValueError(
                "attack-surface monitoring events "
                "must be an object"
            )

        if not isinstance(
            data.get(
                "latest_snapshot"
            ),
            dict,
        ):

            raise ValueError(
                "latest_snapshot must be an object"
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


    def source_specs(
        self,
    ) -> Dict[str, Tuple[Path, str]]:

        result = {}

        for (
            source_name,
            (
                filename,
                collection_key,
            ),
        ) in self.DEFAULT_SOURCES.items():

            result[
                source_name
            ] = (
                self.source_directory
                / filename,
                collection_key,
            )

        return result


    def collect_snapshot(
        self,
        *,
        source_specs: Optional[
            Mapping[
                str,
                Tuple[Path, str],
            ]
        ] = None,
    ) -> Dict[str, Any]:

        specs = (
            dict(
                source_specs
            )
            if source_specs is not None
            else self.source_specs()
        )

        sources: Dict[str, Any] = {}
        errors: List[Dict[str, str]] = []

        for (
            source_name,
            (
                path,
                collection_key,
            ),
        ) in specs.items():

            source_path = Path(
                path
            )

            try:

                if not source_path.exists():

                    raise FileNotFoundError(
                        str(
                            source_path
                        )
                    )

                data = json.loads(
                    source_path.read_text(
                        encoding="utf-8-sig"
                    )
                )

                collection = data.get(
                    collection_key
                )

                if not isinstance(
                    collection,
                    dict,
                ):

                    raise ValueError(
                        "collection is not an object: "
                        + collection_key
                    )

                records = {}

                for (
                    object_id,
                    record,
                ) in collection.items():

                    normalized_id = self._text(
                        object_id
                    )

                    if not normalized_id:

                        raise ValueError(
                            "empty object identity"
                        )

                    records[
                        normalized_id
                    ] = {
                        "fingerprint":
                            self.fingerprint(
                                record
                            ),
                        "record":
                            deepcopy(
                                record
                            ),
                    }

                sources[
                    source_name
                ] = {
                    "available":
                        True,
                    "collection_key":
                        collection_key,
                    "record_count":
                        len(
                            records
                        ),
                    "records":
                        records,
                }

            except Exception as exc:

                sources[
                    source_name
                ] = {
                    "available":
                        False,
                    "collection_key":
                        collection_key,
                    "record_count":
                        None,
                    "records":
                        {},
                    "error":
                        (
                            type(
                                exc
                            ).__name__
                            + ": "
                            + str(
                                exc
                            )
                        ),
                }

                errors.append(
                    {
                        "source_name":
                            source_name,
                        "error":
                            sources[
                                source_name
                            ][
                                "error"
                            ],
                    }
                )

        return {
            "sources":
                sources,
            "source_errors":
                errors,
        }


    def _event(
        self,
        *,
        source_name: str,
        object_id: str,
        change_type: str,
        previous: Optional[Dict[str, Any]],
        current: Optional[Dict[str, Any]],
        detected_at: str,
    ) -> Dict[str, Any]:

        if change_type not in self.CHANGE_TYPES:

            raise ValueError(
                "invalid attack-surface change type"
            )

        previous_fingerprint = (
            previous.get(
                "fingerprint"
            )
            if previous is not None
            else None
        )

        current_fingerprint = (
            current.get(
                "fingerprint"
            )
            if current is not None
            else None
        )

        monitoring_event_id = self.event_id(
            source_name=
                source_name,
            object_id=
                object_id,
            change_type=
                change_type,
            previous_fingerprint=
                previous_fingerprint,
            current_fingerprint=
                current_fingerprint,
        )

        return {
            "monitoring_event_id":
                monitoring_event_id,
            "source_name":
                source_name,
            "object_id":
                object_id,
            "change_type":
                change_type,
            "previous_fingerprint":
                previous_fingerprint,
            "current_fingerprint":
                current_fingerprint,
            "previous_record":
                (
                    deepcopy(
                        previous.get(
                            "record"
                        )
                    )
                    if previous is not None
                    else None
                ),
            "current_record":
                (
                    deepcopy(
                        current.get(
                            "record"
                        )
                    )
                    if current is not None
                    else None
                ),
            "detected_at":
                detected_at,
            "monitoring_status":
                "detected",
            "architecture_id":
                "platform-security-architecture",
            "component_id":
                "3.1.18",
        }


    def run(
        self,
        *,
        source_specs: Optional[
            Mapping[
                str,
                Tuple[Path, str],
            ]
        ] = None,
    ) -> Dict[str, Any]:

        collected = self.collect_snapshot(
            source_specs=
                source_specs
        )

        now = self._now()

        with self._lock:

            previous_snapshot = deepcopy(
                self._data[
                    "latest_snapshot"
                ]
            )

            baseline = not bool(
                previous_snapshot.get(
                    "initialized"
                )
            )

            current_sources = deepcopy(
                collected[
                    "sources"
                ]
            )

            effective_sources = {}

            events = []

            source_counts = {}

            previous_sources = (
                previous_snapshot.get(
                    "sources"
                )
                or {}
            )

            for (
                source_name,
                current_source,
            ) in current_sources.items():

                previous_source = (
                    previous_sources.get(
                        source_name
                    )
                    or {
                        "available":
                            True,
                        "records":
                            {},
                    }
                )

                if not current_source.get(
                    "available"
                ):

                    effective_sources[
                        source_name
                    ] = deepcopy(
                        previous_source
                    )

                    source_counts[
                        source_name
                    ] = None

                    continue

                effective_sources[
                    source_name
                ] = deepcopy(
                    current_source
                )

                source_counts[
                    source_name
                ] = current_source.get(
                    "record_count",
                    0,
                )

                if baseline:
                    continue

                previous_records = (
                    previous_source.get(
                        "records"
                    )
                    or {}
                )

                current_records = (
                    current_source.get(
                        "records"
                    )
                    or {}
                )

                previous_ids = set(
                    previous_records
                )

                current_ids = set(
                    current_records
                )

                for object_id in sorted(
                    current_ids
                    - previous_ids
                ):

                    events.append(
                        self._event(
                            source_name=
                                source_name,
                            object_id=
                                object_id,
                            change_type=
                                "added",
                            previous=None,
                            current=
                                current_records[
                                    object_id
                                ],
                            detected_at=
                                now,
                        )
                    )

                for object_id in sorted(
                    previous_ids
                    - current_ids
                ):

                    events.append(
                        self._event(
                            source_name=
                                source_name,
                            object_id=
                                object_id,
                            change_type=
                                "removed",
                            previous=
                                previous_records[
                                    object_id
                                ],
                            current=None,
                            detected_at=
                                now,
                        )
                    )

                for object_id in sorted(
                    previous_ids
                    & current_ids
                ):

                    previous_record = (
                        previous_records[
                            object_id
                        ]
                    )

                    current_record = (
                        current_records[
                            object_id
                        ]
                    )

                    if (
                        previous_record.get(
                            "fingerprint"
                        )
                        ==
                        current_record.get(
                            "fingerprint"
                        )
                    ):

                        continue

                    events.append(
                        self._event(
                            source_name=
                                source_name,
                            object_id=
                                object_id,
                            change_type=
                                "changed",
                            previous=
                                previous_record,
                            current=
                                current_record,
                            detected_at=
                                now,
                        )
                    )

            for event in events:

                event_id = event[
                    "monitoring_event_id"
                ]

                existing = self._data[
                    "events"
                ].get(
                    event_id
                )

                stored = deepcopy(
                    event
                )

                if existing is not None:

                    stored[
                        "first_detected_at"
                    ] = (
                        existing.get(
                            "first_detected_at"
                        )
                        or existing.get(
                            "detected_at"
                        )
                        or now
                    )

                if existing is None:

                    stored[
                        "first_detected_at"
                    ] = now

                stored[
                    "last_detected_at"
                ] = now

                self._data[
                    "events"
                ][event_id] = stored

            added_count = sum(
                1
                for event in events
                if event[
                    "change_type"
                ]
                == "added"
            )

            changed_count = sum(
                1
                for event in events
                if event[
                    "change_type"
                ]
                == "changed"
            )

            removed_count = sum(
                1
                for event in events
                if event[
                    "change_type"
                ]
                == "removed"
            )

            incomplete = bool(
                collected[
                    "source_errors"
                ]
            )

            snapshot_material = {
                "sources":
                    effective_sources,
            }

            run_identifier = self.run_id(
                snapshot_material
            )

            latest_run = {
                "run_id":
                    run_identifier,
                "run_status":
                    (
                        "incomplete"
                        if incomplete
                        else "complete"
                    ),
                "baseline":
                    baseline,
                "observed_at":
                    now,
                "source_counts":
                    source_counts,
                "source_errors":
                    deepcopy(
                        collected[
                            "source_errors"
                        ]
                    ),
                "added_count":
                    added_count,
                "changed_count":
                    changed_count,
                "removed_count":
                    removed_count,
                "event_count":
                    len(
                        events
                    ),
            }

            self._data[
                "latest_snapshot"
            ] = {
                "initialized":
                    True,
                "observed_at":
                    now,
                "sources":
                    effective_sources,
            }

            self._data[
                "latest_run"
            ] = latest_run

            self._save()

            return {
                "run":
                    deepcopy(
                        latest_run
                    ),
                "events":
                    deepcopy(
                        events
                    ),
            }


    def list_events(
        self,
        *,
        source_name: Optional[str] = None,
        change_type: Optional[str] = None,
        monitoring_status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:

        with self._lock:

            events = deepcopy(
                list(
                    self._data[
                        "events"
                    ].values()
                )
            )

        filters = {
            "source_name":
                source_name,
            "change_type":
                change_type,
            "monitoring_status":
                monitoring_status,
        }

        for field, value in filters.items():

            if value is None:
                continue

            normalized = self._text(
                value
            ).lower()

            events = [
                event
                for event
                in events
                if self._text(
                    event.get(
                        field
                    )
                ).lower()
                == normalized
            ]

        return events


    def latest_run(
        self,
    ) -> Optional[Dict[str, Any]]:

        with self._lock:

            return deepcopy(
                self._data.get(
                    "latest_run"
                )
            )


    def event_count(
        self,
    ) -> int:

        with self._lock:

            return len(
                self._data[
                    "events"
                ]
            )


_default_monitor = None


def get_security_attack_surface_monitoring():
    global _default_monitor

    if _default_monitor is None:

        _default_monitor = (
            SecurityAttackSurfaceMonitoring()
        )

    return _default_monitor
