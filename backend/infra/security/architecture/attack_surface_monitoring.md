# LinkCraftor Attack-Surface Monitoring

## Document Control

Architecture: Platform Security Architecture
Phase: 3 - Asset Inventory & Attack-Surface Management
Component: 3.1.18 Attack-Surface Monitoring
Version: 1.0.0
Status: Active Security Architecture
Architecture ID: platform-security-architecture

## 1. Purpose

PSA 3.1.18 provides deterministic monitoring of LinkCraftor's governed
attack-surface state.

It compares successive canonical security snapshots and identifies additions,
changes, and removals without mutating the underlying source inventories.

## 2. Monitoring Role

3.1.18 is a security-governance snapshot and delta monitoring layer.

It is not:

- an AWS scanner.
- a Terraform execution engine.
- an API gateway.
- a FastAPI route mutator.
- a vulnerability scanner.
- a remediation engine.
- an internal scheduler.
- a Universal Runtime worker.

## 3. Canonical Inputs

Initial monitoring inputs are:

- PSA 3.1.13 Internet-Exposed Asset Discovery.
- PSA 3.1.14 Shadow Infrastructure Detection.
- PSA 3.1.15 Shadow API Detection.
- PSA 3.1.16 Asset Ownership Assignment.
- PSA 3.1.17 Asset Criticality Classification.

The corresponding canonical persistent collections are:

- security_internet_exposed_assets.json / observations.
- security_shadow_infrastructure.json / findings.
- security_shadow_apis.json / findings.
- security_asset_ownership.json / assignments.
- security_asset_criticality.json / classifications.

## 4. Source Authority Rule

Each originating PSA component remains authoritative for its own records.

3.1.18 must never become the source authority for exposure, shadow assets,
ownership, or criticality.

Canonical source policy identifier:

source-stores-remain-authoritative

## 5. Read-Only Source Policy

3.1.18 reads canonical source stores.

It must never rewrite those source stores.

Canonical mutation policy identifier:

read-only-source-monitoring

## 6. Snapshot Model

A monitoring run collects a normalized current snapshot of the available
canonical sources.

The snapshot preserves source name, object identity, object content, and a
deterministic fingerprint.

## 7. Baseline Run

The first successful monitoring run creates the baseline.

The baseline does not classify all existing records as newly added attack
surface.

This prevents initial deployment from producing false change alerts.

## 8. Delta Model

After a baseline exists, a monitoring run compares current state with the
previous successful snapshot.

Supported change types are:

- added.
- changed.
- removed.

## 9. Added State

An object is added when it exists in the current source snapshot but did not
exist in the previous snapshot for that source.

## 10. Changed State

An object is changed when the same source object identity exists in both
snapshots but its canonical content fingerprint differs.

## 11. Removed State

An object is removed when it existed in the previous successful snapshot and
is absent from the current successful snapshot for the same available source.

Removal detection does not delete the underlying object.

## 12. Fail-Closed Source Availability Rule

A missing, unreadable, malformed, or structurally invalid source must never be
interpreted as removal of every previously observed object from that source.

When a source cannot be collected:

- the monitoring run records a source error.
- the run becomes incomplete.
- previous state for that source is retained.
- removal events are not generated for that unavailable source.

Canonical policy identifier:

unavailable-source-never-implies-removal

## 13. Deterministic Monitoring Event Identity

Monitoring events use:

SEC-ASM-<DETERMINISTIC-ID>

The deterministic event identity is derived from:

- source name.
- object identity.
- change type.
- previous fingerprint.
- current fingerprint.

## 14. Monitoring Event Content

A monitoring event may contain:

- monitoring_event_id.
- source_name.
- object_id.
- change_type.
- previous_fingerprint.
- current_fingerprint.
- previous_record.
- current_record.
- detected_at.
- monitoring_status.

## 15. Monitoring Status

Supported event states are:

- detected.
- acknowledged.
- resolved.
- false-positive.

3.1.18 does not automatically resolve or remediate events.

## 16. Internet Exposure Boundary

PSA 3.1.13 remains authoritative for Internet-exposed asset discovery.

3.1.18 monitors changes in those observations.

It does not independently determine Internet exposure.

## 17. Shadow Infrastructure Boundary

PSA 3.1.14 remains authoritative for shadow infrastructure detection.

3.1.18 monitors changes in those findings.

It does not perform cloud discovery or Terraform reconciliation itself.

## 18. Shadow API Boundary

PSA 3.1.15 remains authoritative for shadow API detection.

3.1.18 monitors changes in those findings.

It never registers, removes, or modifies FastAPI routes.

## 19. Ownership Boundary

PSA 3.1.16 remains authoritative for asset ownership.

3.1.18 may monitor ownership-state changes, including orphaned ownership
records.

It does not assign owners.

## 20. Criticality Boundary

PSA 3.1.17 remains authoritative for asset criticality.

3.1.18 may preserve criticality context for later prioritization.

It does not classify asset criticality.

## 21. Scheduling Boundary

3.1.18 does not define or own an internal scheduler.

The monitoring engine is safe to invoke repeatedly.

Automated scheduling, managed periodic execution, EventBridge integration,
external ASM collectors, or other triggering mechanisms may be integrated
later through their approved execution authorities.

Canonical execution boundary identifier:

on-demand-deterministic-monitor-no-internal-scheduler

## 22. Universal Runtime Boundary

3.1.18 does not register itself with Universal Runtime or Universal
Coordination as part of this PSA phase.

Comprehensive Runtime and Coordination registration remains a separate
governed integration project.

## 23. Security Telemetry Boundary

Existing Security Evidence Telemetry and Owner Security Control Tower
capabilities may consume certified monitoring evidence later.

3.1.18 does not replace those systems.

Direct telemetry publishing is not required for 3.1.18 certification.

## 24. Remediation Boundary

PSA 3.1.19 Unauthorized Asset Removal owns governed removal and remediation.

3.1.18 never deletes attack-surface assets.

Canonical remediation boundary identifier:

monitor-detects-remediation-deferred-to-3.1.19

## 25. Certification Boundary

PSA 3.1.20 Asset and Attack-Surface Certification owns final Phase 3
certification.

3.1.18 provides monitoring evidence for that certification.

## 26. Empty Source Stores

Current source stores may contain zero production records.

Zero current records does not prove there is no real attack surface.

It means only that no canonical records are currently represented in those
stores.

## 27. Monitoring Summary

Each monitoring run records a summary containing:

- run identifier.
- run status.
- baseline flag.
- source counts.
- source errors.
- added count.
- changed count.
- removed count.
- event count.
- observed timestamp.

## 28. Requirements

PSA 3.1.18 must:

- create deterministic snapshots.
- create a baseline without false added events.
- compare subsequent snapshots.
- detect additions.
- detect changes.
- detect removals.
- fail closed on unavailable sources.
- preserve previous state for unavailable sources.
- never treat unavailable source as mass removal.
- generate deterministic SEC-ASM event IDs.
- never mutate source stores.
- never mutate FastAPI routes.
- never execute AWS or Terraform operations.
- never perform remediation.
- avoid internal scheduling.
- avoid Universal Runtime registration.
- integrate with the Central Architecture Registry.
- preserve 3.1.19 and 3.1.20 boundaries.

## 29. Completion Statement

PSA 3.1.18 establishes LinkCraftor's deterministic attack-surface snapshot and
delta monitoring layer while keeping source discovery, execution, scheduling,
remediation, telemetry, and certification authorities correctly separated.

## 30. Canonical Runtime Integration Boundary

3.1.18 does not register itself with Universal Runtime or Universal Coordination as part of the current PSA implementation.

Any future runtime integration requires a separate approved architecture and integration process.
