
from datetime import datetime, timezone


class SecurityUnauthorizedAssetGovernance:
    """
    Read-only validation of existing security governance records.

    An exception or accepted risk never authorizes asset deletion.
    """

    @staticmethod
    def _valid_expiration(value):
        try:
            expiry = datetime.fromisoformat(value)
            return (
                expiry.tzinfo is not None
                and expiry > datetime.now(timezone.utc)
            )
        except (TypeError, ValueError):
            return False

    @staticmethod
    def _lookup(registry, record_id):
        if registry is None or not record_id:
            return None
        try:
            return registry.get(record_id)
        except (KeyError, ValueError, TypeError):
            return None

    @staticmethod
    def _has_controls(value):
        if not isinstance(value, (list, tuple)):
            return False
        return bool(value) and all(
            isinstance(item, str) and bool(item.strip())
            for item in value
        )

    def check_exception(
        self,
        *,
        registry,
        exception_id,
        source_asset_id,
        environment,
        control_id,
    ):
        record = self._lookup(registry, exception_id)

        if not isinstance(record, dict):
            return False

        scope = record.get("scope")

        if not isinstance(scope, dict):
            return False

        return all((
            record.get("exception_id", "").upper()
                == str(exception_id).upper(),
            record.get("status") == "approved",
            self._valid_expiration(record.get("expires_at")),
            record.get("architecture_id")
                == "platform-security-architecture",
            record.get("control_id") == control_id,
            scope.get("source_asset_id") == source_asset_id,
            scope.get("affected_environment") == environment,
            bool(str(record.get("risk_owner") or "").strip()),
            self._has_controls(record.get("compensating_controls")),
        ))


    def check_risk_asset_scope(
        self,
        *,
        registry,
        risk_id,
        source_component,
        source_asset_id,
        environment,
    ):
        """
        Verify that an authoritative, accepted risk explicitly
        covers this remediation source, asset, and environment.

        No missing or wildcard scope is accepted.
        This does not authorize removal.
        """
        values = (
            risk_id,
            source_component,
            source_asset_id,
            environment,
        )

        if not all(
            isinstance(value, str) and value.strip()
            for value in values
        ):
            return False

        if registry is None:
            return False

        try:
            record = registry.get(risk_id)
        except KeyError:
            return False

        if not isinstance(record, dict):
            return False

        scope = record.get("remediation_scope")

        if not isinstance(scope, dict):
            return False

        expected = {
            "source_component": source_component,
            "source_asset_id": source_asset_id,
            "affected_environment": environment,
        }

        if record.get("risk_id") != risk_id:
            return False

        if record.get("architecture_id") != (
            "platform-security-architecture"
        ):
            return False

        if record.get("status") != "accepted":
            return False

        if record.get("severity") in (
            None, "", "unscored"
        ):
            return False

        for field, value in expected.items():
            actual = scope.get(field)

            if (
                not isinstance(actual, str)
                or not actual.strip()
                or actual != value
            ):
                return False

        return True

    def check_risk_acceptance(
        self,
        *,
        registry,
        acceptance_id,
        risk_id,
    ):
        record = self._lookup(registry, acceptance_id)

        if not isinstance(record, dict):
            return False

        if record.get("acceptance_id", "").upper() != str(
            acceptance_id
        ).upper():
            return False

        if record.get("status") != "approved":
            return False

        if record.get("risk_id") != risk_id:
            return False

        if not self._valid_expiration(record.get("expires_at")):
            return False

        if not str(record.get("approver") or "").strip():
            return False

        severity = record.get("risk_severity")

        if severity in (None, "unscored"):
            return False

        if severity in ("high", "critical"):
            if record.get("platform_owner_approved") is not True:
                return False

        if severity == "critical":
            if record.get("sarb_approved") is not True:
                return False

        return True

    @staticmethod
    def operational_removal_authorized(*args, **kwargs):
        # Governance references cannot grant destructive authority.
        return False
