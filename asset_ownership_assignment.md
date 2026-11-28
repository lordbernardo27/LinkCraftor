# LinkCraftor Asset Ownership Assignment

## Document Control

Architecture: Platform Security Architecture
Phase: 3 - Asset Inventory & Attack-Surface Management
Component: 3.1.16 Asset Ownership Assignment
Version: 1.0.0
Status: Active Security Architecture
Architecture ID: platform-security-architecture

## 1. Purpose

PSA 3.1.16 provides the authoritative security-wide ownership assignment layer
for LinkCraftor assets.

Individual asset inventories may preserve ownership references, but they do not
become independent ownership authorities.

## 2. Governance Foundation

PSA 1.1.13 Security Control Ownership defines foundational ownership principles.

3.1.16 applies compatible governance semantics to assets without replacing
security-control ownership.

Every material asset should have a clearly designated accountable owner.

Operational tasks may be delegated, but accountability must remain explicit.

## 3. Asset Scope

3.1.16 may govern ownership for assets originating from:

- 3.1.1 Hardware Asset Inventory.
- 3.1.2 Software Asset Inventory.
- 3.1.3 Cloud Resource Inventory.
- 3.1.4 Application Inventory.
- 3.1.5 Service and Microservice Inventory.
- 3.1.6 API Inventory.
- 3.1.7 Data Asset Inventory.
- 3.1.8 Identity Inventory.
- 3.1.9 Domain and Subdomain Inventory.
- 3.1.10 Certificate Inventory.
- 3.1.11 Third-Party Integration Inventory.
- 3.1.12 Open-Source Component Inventory.
- 3.1.13 Internet-Exposed Asset Discovery.
- 3.1.14 Shadow Infrastructure Detection.
- 3.1.15 Shadow API Detection.

## 4. Canonical Asset Identity

An ownership assignment binds to:

- source_component.
- asset_type.
- source_asset_id.

The ownership system does not replace the source inventory's asset identity.

## 5. Accountable Owner

Every active ownership assignment must identify one accountable owner.

The accountable owner owns the outcome and remains accountable even where
operational or technical work is delegated.

Multiple operational participants do not remove the need for a clear
accountable owner.

## 6. Ownership Dimensions

The universal ownership model supports:

- accountable_owner_reference.
- business_owner_reference.
- technical_owner_reference.
- operational_owner_reference.
- security_owner_reference.
- cost_owner_reference.
- data_owner_reference.
- reviewer_reference.

Not every dimension applies to every asset.

Accountable ownership remains the minimum authoritative ownership requirement.

## 7. Operational Custodian Relationship

Where applicable, operational_owner_reference represents the day-to-day
operational custodian.

Operational custody does not automatically transfer accountability.

## 8. Technical Ownership

technical_owner_reference identifies the technical authority responsible for
implementation, configuration, or technical stewardship where applicable.

Technical ownership does not automatically imply accountable ownership.

## 9. Security Ownership

security_owner_reference identifies the relevant security authority where
applicable.

Security ownership does not automatically imply operational control.

## 10. Business Ownership

business_owner_reference identifies the relevant business authority where
applicable.

## 11. Cost Ownership

cost_owner_reference may be used for cloud or other cost-bearing resources.

## 12. Data Ownership

data_owner_reference may be used where an asset processes, stores, governs, or
represents data requiring explicit data ownership.

## 13. Reviewer

reviewer_reference may identify an independent or designated ownership reviewer.

Review authority does not automatically become ownership authority.

## 14. Ownership Status Model

Supported ownership states are:

- assigned.
- under-review.
- transfer-pending.
- orphaned.
- retired.

## 15. Assignment Evidence

Each assignment must preserve assignment evidence.

Evidence should explain the source or authority for the assignment.

Examples may include:

- architecture decision.
- approved governance record.
- owner acceptance record.
- migration record.
- organizational assignment.
- security review.

## 16. Assignment Date

Each ownership record must preserve assignment date.

## 17. Review Date

Each ownership record must preserve a review date.

Ownership must be reviewable and must not remain indefinitely unreviewed.

## 18. Ownership Acceptance

Ownership should be deliberately assigned and accepted.

3.1.16 records assignment state but does not itself implement human workflow or
identity confirmation.

## 19. Ownership Transfer

Ownership transfer must be controlled.

A transfer must not silently leave a material asset ownerless.

transfer-pending may be used while an approved transfer is underway.

## 20. Orphaned Asset

An asset is ownership-orphaned when no valid accountable ownership assignment
exists.

An orphaned record remains visible for investigation and remediation.

3.1.16 does not delete the underlying asset.

## 21. Asset Inventory Boundary

Asset inventories remain authoritative for their asset records.

3.1.16 remains authoritative for security-wide asset ownership assignment.

Asset inventories may preserve ownership references as projections or metadata.

## 22. Cloud Ownership Boundary

Cloud architecture defines ownership dimensions including business, technical,
operational, security, cost, and data ownership.

3.1.16 provides the security-wide authoritative assignment record.

## 23. owner-web Boundary

The application type owner-web is an application classification.

It is not an ownership assignment and must never be interpreted as an owner
identity.

## 24. Identity Boundary

3.1.16 stores owner references, not authentication credentials.

It does not create identities, accounts, roles, credentials, sessions, or
permissions.

Identity authority remains with the appropriate identity architecture.

## 25. Authorization Boundary

Ownership does not grant authorization.

An owner may be accountable for an asset without possessing technical access to
that asset.

Authorization remains governed by later PSA authorization phases.

## 26. Criticality Boundary

PSA 3.1.17 Asset Criticality Classification owns authoritative asset
criticality.

Ownership does not determine criticality automatically.

## 27. Monitoring Boundary

PSA 3.1.18 Attack-Surface Monitoring owns continuous attack-surface monitoring.

3.1.16 may expose orphaned ownership records for later monitoring.

## 28. Removal Boundary

PSA 3.1.19 Unauthorized Asset Removal owns removal and remediation.

3.1.16 never deletes assets.

## 29. Certification Boundary

PSA 3.1.20 Asset and Attack-Surface Certification owns final Phase 3
certification.

## 30. Owner Control Tower Boundary

Phase 31 Owner's Platform Security Control Tower may consume ownership summary
information later.

3.1.16 does not implement the Control Tower.

## 31. Deterministic Ownership Identity

Ownership assignments use:

SEC-OWN-<DETERMINISTIC-ID>

The deterministic identity is derived from:

- source_component.
- asset_type.
- source_asset_id.

One canonical current ownership record exists for each asset identity.

## 32. Required Fields

Every ownership record must contain:

- security_asset_ownership_id.
- source_component.
- asset_type.
- source_asset_id.
- accountable_owner_reference.
- ownership_status.
- assignment_evidence.
- assignment_date.
- review_date.

## 33. Optional Fields

Supported optional ownership dimensions are:

- business_owner_reference.
- technical_owner_reference.
- operational_owner_reference.
- security_owner_reference.
- cost_owner_reference.
- data_owner_reference.
- reviewer_reference.
- notes.

## 34. Fail-Closed Rules

An assignment must fail validation when:

- source_component is missing.
- asset_type is missing.
- source_asset_id is missing.
- ownership_status is invalid.
- accountable owner is missing for active assignment states.
- assignment evidence is missing.
- assignment date is missing.
- review date is missing.

An orphaned ownership record may explicitly have no accountable owner.

## 35. Source Asset Mutation Boundary

3.1.16 must not mutate:

- source asset IDs.
- source asset status.
- source inventory records.
- FastAPI routes.
- cloud resources.
- domains.
- certificates.
- identities.
- applications.
- services.

It stores ownership assignments separately.

## 36. Ownership Query Model

The registry must support queries by:

- source_component.
- asset_type.
- source_asset_id.
- accountable_owner_reference.
- ownership_status.

It must also expose orphaned assignments.

## 37. Current Operational State

Current Phase 3 source registries may contain zero production asset records.

Zero ownership assignments therefore does not prove that no real assets require
ownership.

The registry provides the authoritative ownership capability required for
future populated inventories.

## 38. Requirements

PSA 3.1.16 must:

- preserve source inventories as asset authorities.
- establish one canonical asset ownership registry.
- support deterministic SEC-OWN identifiers.
- require accountable ownership for active assignment states.
- support cloud ownership dimensions.
- preserve assignment evidence.
- preserve assignment and review dates.
- support ownership lifecycle state.
- support explicit orphaned state.
- prevent owner-web from becoming an owner identity.
- distinguish accountability from operational custody.
- distinguish ownership from authorization.
- never mutate source assets.
- expose orphaned ownership records.
- integrate with the Central Architecture Registry.
- preserve 3.1.17 through 3.1.20 boundaries.

## 39. Completion Statement

PSA 3.1.16 establishes LinkCraftor's authoritative security-wide asset ownership
assignment layer while preserving all source inventories as their respective
asset authorities.

## 40. Canonical Source Asset Policy Identifier

The canonical source-asset authority policy identifier is:

source-inventories-remain-authoritative

This means each originating inventory remains authoritative for the asset
record itself, while PSA 3.1.16 remains authoritative only for security-wide
asset ownership assignment.
