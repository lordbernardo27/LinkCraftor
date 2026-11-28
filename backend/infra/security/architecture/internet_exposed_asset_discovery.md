# LinkCraftor Internet-Exposed Asset Discovery

## Document Control

Architecture: Platform Security Architecture
Phase: 3 - Asset Inventory & Attack-Surface Management
Component: 3.1.13 Internet-Exposed Asset Discovery
Version: 1.0.0
Status: Active Security Architecture
Architecture ID: platform-security-architecture

## 1. Purpose

PSA 3.1.13 provides the security discovery and correlation layer for assets
that are explicitly known to be reachable from the public Internet.

It does not become the authoritative inventory for applications, services,
domains, APIs, cloud resources, certificates, or third-party integrations.

## 2. Security Identifier

Internet-exposure discovery records use:

SEC-EXP-<DETERMINISTIC-ID>

The identifier represents an exposure observation.

It does not replace the security identifier of the underlying asset.

## 3. Source Authorities

3.1.13 consumes evidence from existing PSA inventories.

Current source authorities include:

- PSA 3.1.3 Cloud Resource Inventory.
- PSA 3.1.4 Application Inventory.
- PSA 3.1.5 Service and Microservice Inventory.
- PSA 3.1.6 API Inventory.
- PSA 3.1.9 Domain and Subdomain Inventory.
- PSA 3.1.10 Certificate Inventory.
- PSA 3.1.11 Third-Party Integration Inventory.

Those inventories remain authoritative for their own assets.

## 4. Explicit Exposure Evidence

An asset may be classified as internet exposed only when authoritative
evidence explicitly establishes Internet exposure.

Current explicit evidence includes:

- application internet_exposed = true.
- service internet_exposed = true.
- domain exposure = internet-exposed.

Future source inventories may provide equivalent explicit exposure signals.

## 5. Non-Inference Rule

PSA 3.1.13 must fail closed with respect to exposure classification.

The system must not infer Internet exposure merely because:

- an API route exists.
- a certificate exists.
- a cloud resource exists.
- an application exists.
- a service exists.
- a third-party integration depends on the Internet.
- a hostname or URL string exists without authoritative exposure evidence.

Unknown exposure remains unknown.

## 6. API Boundary

PSA 3.1.6 remains the API inventory authority.

API routes are not automatically Internet-exposed.

A future explicit API exposure signal may be consumed by 3.1.13.

## 7. Cloud Boundary

PSA 3.1.3 remains the cloud-resource authority.

Cloud resources are not automatically Internet-exposed.

Public-facing cloud evidence must be explicit before 3.1.13 creates an
exposure observation.

## 8. Certificate Boundary

PSA 3.1.10 remains the certificate inventory authority.

A TLS certificate does not by itself prove that an asset is Internet exposed.

Certificate metadata may correlate to an already-established exposure.

## 9. Third-Party Boundary

PSA 3.1.11 remains the Third-Party Integration Inventory authority.

internet_dependency = true means that LinkCraftor depends on an Internet
connection to reach that provider.

It does not mean the LinkCraftor asset itself is publicly reachable.

## 10. Discovery Record

An exposure observation may contain:

- security_exposure_id.
- source_component.
- source_asset_id.
- asset_type.
- environment.
- evidence_type.
- evidence_value.
- hostname.
- endpoint.
- protocol.
- port.
- first_seen_at.
- last_seen_at.
- discovery_status.
- evidence.

## 11. Discovery Status

Supported states are:

- observed.
- confirmed.
- stale.
- remediated.
- false-positive.
- unknown.

## 12. Correlation

Multiple observations may refer to related assets.

3.1.13 may preserve references between:

- domain.
- application.
- service.
- API.
- certificate.
- cloud resource.

It does not merge or rewrite the authoritative source records.

## 13. Current Population State

The existence of this discovery capability does not imply that current source
inventories already contain production assets.

An empty source inventory produces zero exposure observations.

Zero observations means no exposure has been recorded by this system.

It does not prove that no Internet-exposed assets exist in reality.

## 14. Shadow Asset Boundary

Unknown or unregistered infrastructure detected during comparison belongs to
PSA 3.1.14 Shadow Infrastructure Detection.

Unknown or unregistered API exposure belongs to PSA 3.1.15 Shadow API
Detection.

## 15. Monitoring Boundary

Continuous attack-surface monitoring remains PSA 3.1.18.

3.1.13 establishes the discovery and correlation foundation.

## 16. Removal Boundary

Unauthorized asset remediation and removal remain PSA 3.1.19.

3.1.13 records evidence but does not delete infrastructure.

## 17. Certification Boundary

Asset and Attack-Surface Certification remains PSA 3.1.20.

## 18. Requirements

PSA 3.1.13 must:

- create deterministic SEC-EXP identity.
- preserve underlying asset authority.
- consume explicit application exposure.
- consume explicit service exposure.
- consume explicit domain exposure.
- fail closed when exposure evidence is absent.
- never treat Internet dependency as public exposure.
- never infer exposure from API existence alone.
- never infer exposure from certificate existence alone.
- never infer exposure from cloud-resource existence alone.
- persist exposure observations.
- support source-component filtering.
- support source-asset lookup.
- support environment filtering.
- support discovery-status filtering.
- integrate with the Central Architecture Registry.
- preserve 3.1.14, 3.1.15, 3.1.18, 3.1.19 and 3.1.20 boundaries.

## 19. Completion Statement

PSA 3.1.13 establishes a fail-closed, evidence-driven Internet-exposure
discovery layer across LinkCraftor security inventories without replacing
their underlying asset authorities.

## 14.1 Explicit Shadow API Boundary

PSA 3.1.15 Shadow API Detection remains authoritative for detecting unknown,
unregistered, or unauthorized APIs that are exposed outside the canonical
API inventory.

PSA 3.1.13 records confirmed Internet-exposure evidence for known assets but
does not replace PSA 3.1.15 Shadow API Detection.
