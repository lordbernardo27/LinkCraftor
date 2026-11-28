# LinkCraftor Open-Source Component Inventory

## Document Control

Architecture: Platform Security Architecture
Phase: 3 - Asset Inventory & Attack-Surface Management
Component: 3.1.12 Open-Source Component Inventory
Version: 1.0.0
Status: Active Security Architecture
Architecture ID: platform-security-architecture

## 1. Purpose

PSA 3.1.12 establishes the canonical security inventory of open-source and
third-party package dependencies used by LinkCraftor software.

The inventory covers package-level dependencies rather than broad software
assets.

## 2. Boundary With PSA 3.1.2

PSA 3.1.2 Software Asset Inventory remains authoritative for broad software
assets.

PSA 3.1.12 is authoritative for:

- open-source libraries.
- package-level dependencies.
- package ecosystems.
- declared version constraints.
- resolved package versions.
- dependency scope.
- package provenance.
- manifest references.
- available license metadata.

3.1.12 does not replace 3.1.2.

## 3. Canonical Dependency Sources

Current dependency authorities include:

- package.json.
- package-lock.json.
- requirements.txt.
- backend/requirements.txt.
- nested package manifests where dependencies exist.

Dependency manifests remain authoritative for dependency declarations and
resolved package versions.

The PSA inventory is a security projection derived from those manifests.

## 4. Security Identifier

Open-source component identifiers use:

SEC-OSS-<DETERMINISTIC-ID>

The identifier is derived deterministically from package ecosystem, package
identity, version information, and where required its manifest provenance.

The security identifier does not replace package-manager identifiers.

## 5. Ecosystems

Supported ecosystems initially include:

- npm.
- pypi.

The model may be extended later for other package ecosystems.

## 6. Core Metadata

Open-source component records may contain:

- security_open_source_id.
- ecosystem.
- package_name.
- version_spec.
- resolved_version.
- dependency_scope.
- direct_dependency.
- development_dependency.
- optional_dependency.
- license.
- manifest_path.
- source_authority.
- package_path.
- first_seen_at.
- last_seen_at.

## 7. Version Semantics

Declared dependency constraints and resolved dependency versions are distinct.

Examples:

- npm declaration: ^5.1.0.
- npm resolved version: 5.1.0.
- Python exact requirement: ==3.1.2.
- Python constrained requirement: >=44,<47.
- Python unpinned requirement: no declared version constraint.

The inventory must preserve these distinctions.

## 8. Direct and Transitive Dependencies

The inventory supports both:

- direct dependencies.
- transitive dependencies.

package.json identifies direct Node dependencies.

package-lock.json provides the resolved Node dependency graph.

Python requirements files currently represent declared Python dependencies.

## 9. Development Dependencies

Development dependencies must remain distinguishable from production/runtime
dependencies.

They must not be silently discarded from the security inventory.

## 10. Optional Dependencies

Optional package dependencies must remain identifiable when source manifest
metadata provides that information.

## 11. License Metadata

License metadata may be recorded when provided by the authoritative dependency
manifest.

Absence of license metadata does not imply that a package is unlicensed.

PSA 3.1.12 does not perform legal license approval.

## 12. Empty Manifests

A dependency manifest containing no dependency declarations does not create
invented package records.

Empty manifests remain valid evidence that no packages were declared there at
the time of inspection.

## 13. SBOM Boundary

PSA 3.1.12 creates the package inventory foundation required for future SBOM
generation.

It does not claim that a complete CycloneDX or SPDX SBOM generation system is
implemented.

## 14. Vulnerability Boundary

PSA 3.1.12 inventories packages.

It does not perform vulnerability scanning.

Vulnerability, Patch and Exposure Management remains Phase 26.

## 15. Software Supply-Chain Boundary

PSA 3.1.12 provides package inventory evidence.

Software Supply-Chain Security remains Phase 13.

Phase 13 may consume this inventory for:

- dependency provenance.
- build integrity.
- package trust.
- dependency policy.
- artifact integrity.
- SBOM governance.

## 16. Update Boundary

PSA 3.1.12 does not automatically update dependencies.

It does not run npm update, pip install, package replacement, dependency
removal, or automated remediation.

## 17. Runtime Boundary

The inventory does not become a package loader or runtime execution authority.

Universal Runtime remains the shared runtime authority.

## 18. Third-Party Integration Boundary

Third-party SaaS, cloud, API, email, payment and external service integrations
remain PSA 3.1.11.

Open-source package dependencies belong to PSA 3.1.12.

## 19. Ownership Boundary

Package ownership references may be added later.

Authoritative Asset Ownership Assignment remains PSA 3.1.16.

## 20. Criticality Boundary

Criticality metadata may be added later.

Authoritative Asset Criticality Classification remains PSA 3.1.17.

## 21. Requirements

PSA 3.1.12 must:

- preserve stable deterministic SEC-OSS identity.
- support npm packages.
- support Python/PyPI requirements.
- distinguish declared constraints from resolved versions.
- preserve direct/transitive dependency distinction.
- preserve development dependency status.
- preserve optional dependency status.
- preserve available license metadata.
- preserve manifest provenance.
- persist inventory records.
- ingest existing dependency authorities without modifying them.
- integrate with the Central Architecture Registry.
- preserve the 3.1.2 software inventory boundary.
- preserve the Phase 13 supply-chain boundary.
- preserve the Phase 26 vulnerability-management boundary.

## 22. Completion Statement

PSA 3.1.12 establishes the canonical package-level security inventory for
LinkCraftor open-source dependencies while preserving package manifests as
the source dependency authorities and preserving PSA 3.1.2 as the broader
software asset inventory.
