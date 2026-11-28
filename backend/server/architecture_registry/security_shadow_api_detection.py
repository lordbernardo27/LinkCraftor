from __future__ import annotations

import hashlib
import json

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any, Dict, List, Optional


class SecurityShadowApiDetection:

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
                / "security_shadow_apis.json"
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


    @staticmethod
    def route_key(
        path: str,
        methods: List[str],
    ) -> str:

        from backend.server.architecture_registry.security_api_inventory_bridge import (
            SecurityApiInventoryBridge,
        )

        return SecurityApiInventoryBridge.route_key(
            path,
            methods,
        )


    @classmethod
    def deterministic_id(
        cls,
        *,
        path: str,
        methods: List[str],
        observation_authority: str = "",
    ) -> str:

        key = cls.route_key(
            path,
            methods,
        )

        material = "|".join(
            [
                key,
                cls._text(
                    observation_authority
                ).lower(),
            ]
        )

        digest = hashlib.sha256(
            material.encode(
                "utf-8"
            )
        ).hexdigest()[:12].upper()

        return (
            "SEC-SHADOW-API-"
            + digest
        )


    def _empty(
        self,
    ) -> Dict[str, Any]:

        return {
            "schema_version":
                "1.0.0",
            "registry_name":
                "LinkCraftor Shadow API Detection",
            "architecture_id":
                "platform-security-architecture",
            "component_id":
                "3.1.15",
            "detection_role":
                "observed-vs-fastapi-runtime-route-reconciliation",
            "operational_authority":
                "fastapi-app-routes",
            "security_inventory_authority":
                "3.1.6-api-inventory",
            "mutation_policy":
                "read-only-runtime-authority",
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
                "shadow API root must be an object"
            )

        if not isinstance(
            data.get(
                "findings"
            ),
            dict,
        ):

            raise ValueError(
                "shadow API findings must be an object"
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


    @classmethod
    def runtime_routes(
        cls,
        app: Any,
    ) -> List[Dict[str, Any]]:

        routes = []

        for route in app.routes:

            path = cls._text(
                getattr(
                    route,
                    "path",
                    "",
                )
            )

            methods = sorted(
                str(method).upper()
                for method in (
                    getattr(
                        route,
                        "methods",
                        set(),
                    )
                    or set()
                )
            )

            if not path:
                continue

            if not methods:
                continue

            routes.append(
                {
                    "path":
                        path,
                    "methods":
                        methods,
                    "route_key":
                        cls.route_key(
                            path,
                            methods,
                        ),
                    "route_name":
                        cls._text(
                            getattr(
                                route,
                                "name",
                                "",
                            )
                        ),
                    "route_class":
                        route.__class__.__name__,
                }
            )

        return routes


    def register_finding(
        self,
        record: Dict[str, Any],
        *,
        replace: bool = False,
    ) -> Dict[str, Any]:

        required = {
            "security_shadow_api_id",
            "path",
            "methods",
            "route_key",
            "finding_status",
            "observation_authority",
        }

        missing = required - set(
            record
        )

        if missing:

            raise ValueError(
                "shadow API finding missing required fields: "
                + ", ".join(
                    sorted(missing)
                )
            )

        finding_id = self._text(
            record[
                "security_shadow_api_id"
            ]
        ).upper()

        if not finding_id.startswith(
            "SEC-SHADOW-API-"
        ):

            raise ValueError(
                "invalid shadow API ID"
            )

        path = self._text(
            record[
                "path"
            ]
        )

        methods = sorted(
            str(method).upper()
            for method in (
                record[
                    "methods"
                ]
                or []
            )
        )

        if not path:

            raise ValueError(
                "path must not be empty"
            )

        if not methods:

            raise ValueError(
                "methods must not be empty"
            )

        expected_key = self.route_key(
            path,
            methods,
        )

        route_key = self._text(
            record[
                "route_key"
            ]
        )

        if route_key != expected_key:

            raise ValueError(
                "route_key does not match "
                "3.1.6 canonical route identity"
            )

        finding_status = self._text(
            record[
                "finding_status"
            ]
        ).lower()

        if finding_status not in (
            self.ALLOWED_STATUSES
        ):

            raise ValueError(
                "invalid finding_status"
            )

        observation_authority = self._text(
            record[
                "observation_authority"
            ]
        )

        if not observation_authority:

            raise ValueError(
                "observation_authority must not be empty"
            )

        stored = deepcopy(
            record
        )

        stored[
            "security_shadow_api_id"
        ] = finding_id

        stored[
            "path"
        ] = path

        stored[
            "methods"
        ] = methods

        stored[
            "route_key"
        ] = expected_key

        stored[
            "finding_status"
        ] = finding_status

        stored[
            "observation_authority"
        ] = observation_authority

        stored[
            "architecture_id"
        ] = (
            "platform-security-architecture"
        )

        stored[
            "component_id"
        ] = "3.1.15"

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
                    "shadow API finding already exists: "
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
        observed_routes: List[Dict[str, Any]],
        runtime_routes: List[Dict[str, Any]],
        observation_authority: str,
    ) -> Dict[str, Any]:

        authority = self._text(
            observation_authority
        )

        if not authority:

            raise ValueError(
                "observation_authority must not be empty"
            )

        runtime_keys = set()

        for route in runtime_routes:

            path = self._text(
                route.get(
                    "path"
                )
            )

            methods = sorted(
                str(method).upper()
                for method in (
                    route.get(
                        "methods"
                    )
                    or []
                )
            )

            if not path:
                continue

            if not methods:
                continue

            runtime_keys.add(
                self.route_key(
                    path,
                    methods,
                )
            )

        known = []
        shadow = []
        incomplete = []

        for observed in observed_routes:

            path = self._text(
                observed.get(
                    "path"
                )
            )

            methods = sorted(
                str(method).upper()
                for method in (
                    observed.get(
                        "methods"
                    )
                    or []
                )
            )

            if (
                not path
                or not methods
            ):

                incomplete.append(
                    deepcopy(
                        observed
                    )
                )

                continue

            key = self.route_key(
                path,
                methods,
            )

            normalized_observed = {
                **deepcopy(
                    observed
                ),
                "path":
                    path,
                "methods":
                    methods,
                "route_key":
                    key,
            }

            if key in runtime_keys:

                known.append(
                    normalized_observed
                )

                continue

            finding_id = (
                self.deterministic_id(
                    path=path,
                    methods=methods,
                    observation_authority=
                        authority,
                )
            )

            finding = {
                "security_shadow_api_id":
                    finding_id,
                "path":
                    path,
                "methods":
                    methods,
                "route_key":
                    key,
                "finding_status":
                    "detected",
                "observation_authority":
                    authority,
                "observed_route":
                    normalized_observed,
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


    def reconcile_against_fastapi(
        self,
        *,
        observed_routes: List[Dict[str, Any]],
        app: Any,
        observation_authority: str,
    ) -> Dict[str, Any]:

        runtime = self.runtime_routes(
            app
        )

        return self.reconcile(
            observed_routes=
                observed_routes,
            runtime_routes=
                runtime,
            observation_authority=
                observation_authority,
        )


    def get(
        self,
        security_shadow_api_id: str,
    ) -> Dict[str, Any]:

        normalized = self._text(
            security_shadow_api_id
        ).upper()

        with self._lock:

            if normalized not in self._data[
                "findings"
            ]:

                raise KeyError(
                    "shadow API finding not found: "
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
        finding_status: Optional[str] = None,
        observation_authority: Optional[str] = None,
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
            "finding_status":
                finding_status,
            "observation_authority":
                observation_authority,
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
                    "findings"
                ]
            )


_default_detection = None


def get_security_shadow_api_detection():
    global _default_detection

    if _default_detection is None:

        _default_detection = (
            SecurityShadowApiDetection()
        )

    return _default_detection
