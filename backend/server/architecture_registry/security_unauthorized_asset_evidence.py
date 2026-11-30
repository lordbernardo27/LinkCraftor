
import json
from pathlib import Path


class SecurityUnauthorizedAssetEvidence:
    """
    Read-only, source-specific evidence verification.

    Finding existence is not evidence of authorization to delete.
    """

    SOURCES = {
        "3.1.13": (
            "security_internet_exposed_assets.json",
            "observations",
            "security_exposure_id",
            "source_asset_id",
        ),
        "3.1.14": (
            "security_shadow_infrastructure.json",
            "findings",
            "security_shadow_infrastructure_id",
            "provider_resource_id",
        ),
        "3.1.15": (
            "security_shadow_apis.json",
            "findings",
            "security_shadow_api_id",
            "route_key",
        ),
        "3.1.18": (
            "security_attack_surface_monitoring.json",
            "events",
            "monitoring_event_id",
            "object_id",
        ),
    }

    def __init__(self, data_directory=None):
        self.data_directory = (
            Path(data_directory)
            if data_directory is not None
            else Path(__file__).with_name("data")
        )

    @staticmethod
    def _text(value):
        return value.strip() if isinstance(value, str) else ""

    @classmethod
    def _same(cls, actual, expected):
        return (
            bool(cls._text(actual))
            and cls._text(actual) == cls._text(expected)
        )

    def verify(
        self,
        *,
        source_component,
        source_asset_id,
        finding_reference,
        affected_environment,
    ):
        component = self._text(source_component)
        asset = self._text(source_asset_id)
        reference = self._text(finding_reference)
        environment = self._text(affected_environment)

        if not all((component, asset, reference, environment)):
            raise ValueError("Source evidence identity is incomplete")

        if component not in self.SOURCES:
            raise ValueError("Unrecognized security evidence source")

        filename, collection, id_field, asset_field = (
            self.SOURCES[component]
        )

        path = self.data_directory / filename

        # Source unavailability always fails closed.
        payload = json.loads(path.read_text(encoding="utf-8-sig"))

        if not isinstance(payload, dict):
            raise ValueError("Invalid authoritative source store")

        if payload.get("component_id") != component:
            raise ValueError("Source component identity mismatch")

        if payload.get("architecture_id") != (
            "platform-security-architecture"
        ):
            raise ValueError("Source architecture mismatch")

        records = payload.get(collection)

        if not isinstance(records, dict):
            raise ValueError("Invalid authoritative record collection")

        record = records.get(reference)

        if not isinstance(record, dict):
            raise ValueError("Authoritative finding not found")

        if not self._same(record.get(id_field), reference):
            raise ValueError("Finding identity mismatch")

        if not self._same(record.get(asset_field), asset):
            raise ValueError("Finding belongs to a different asset")

        if record.get("architecture_id") not in (
            None, "platform-security-architecture"
        ):
            raise ValueError("Finding architecture mismatch")

        if record.get("component_id") not in (None, component):
            raise ValueError("Finding component mismatch")

        # A route finding may not carry an environment field.
        # Never invent an environment assertion.
        recorded_environment = record.get("environment")

        environment_verified = (
            isinstance(recorded_environment, str)
            and bool(recorded_environment.strip())
        )

        if environment_verified:
            if recorded_environment.strip() != environment:
                raise ValueError("Finding environment mismatch")

        if component == "3.1.13":
            if not self._text(record.get("evidence_type")):
                raise ValueError("Exposure evidence type missing")
            if not self._text(record.get("evidence_value")):
                raise ValueError("Exposure evidence value missing")

        if component == "3.1.14":
            if not self._text(record.get("provider")):
                raise ValueError("Infrastructure provider missing")
            if not self._text(record.get("evidence_source")):
                raise ValueError("Infrastructure provenance missing")
            if not environment_verified:
                raise ValueError("Infrastructure environment missing")

        if component == "3.1.15":
            if not self._text(record.get("observation_authority")):
                raise ValueError("API observation authority missing")
            if not self._text(record.get("path")):
                raise ValueError("API path missing")
            if not isinstance(record.get("methods"), list):
                raise ValueError("API methods missing")
            if not record["methods"]:
                raise ValueError("API methods empty")

        if component == "3.1.18":
            if not self._text(record.get("source_name")):
                raise ValueError("Monitoring source name missing")
            if record.get("change_type") not in {
                "added", "changed", "removed"
            }:
                raise ValueError("Invalid monitoring change type")

        # A finding may be authentic but still require investigation.
        # This method does not determine whether an asset is unauthorized.
        return {
            "verified": True,
            "source_component": component,
            "source_asset_id": asset,
            "finding_reference": reference,
            "environment_verified": environment_verified,
            "operational_removal_authorized": False,
        }
