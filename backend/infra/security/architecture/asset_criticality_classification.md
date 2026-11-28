# LinkCraftor Asset Criticality Classification

## Document Control

Architecture: Platform Security Architecture
Phase: 3 - Asset Inventory & Attack-Surface Management
Component: 3.1.17 Asset Criticality Classification
Version: 1.0.0
Status: Active Security Architecture
Architecture ID: platform-security-architecture

## 1. Purpose

PSA 3.1.17 provides the authoritative security-wide criticality
classification layer for LinkCraftor assets.

Individual asset inventories may preserve criticality metadata or references,
but they do not become independent criticality authorities.

## 2. Canonical Vocabulary

LinkCraftor already uses the canonical qualitative security vocabulary:

- low.
- medium.
- high.
- critical.

PSA 3.1.17 reuses those normalized terms for asset criticality.

It additionally supports:

- unclassified.

Unclassified means authoritative asset criticality has not yet been
established.

## 3. Risk Severity Boundary

Asset criticality is not risk severity.

Risk severity may depend on likelihood, impact, controls, residual risk, and
other risk-model factors.

Asset criticality expresses how important an asset is to LinkCraftor's
security, operations, business continuity, data protection, or platform
function.

3.1.17 must never calculate asset criticality using the Phase 2
likelihood-times-impact risk formula.

## 4. Data Classification Boundary

Data sensitivity and data classification are not asset criticality.

A data asset may have:

- sensitivity.
- privacy classification.
- information classification.
- asset criticality.

Those concepts may influence one another but remain independently governed.

## 5. Exposure Boundary

Internet exposure does not automatically determine criticality.

A public asset may be low, medium, high, or critical.

A private asset may also be critical.

PSA 3.1.13 remains authoritative for Internet-exposure discovery.

## 6. Ownership Boundary

PSA 3.1.16 remains authoritative for asset ownership.

Ownership does not automatically determine criticality.

The same owner may be responsible for assets with different criticality levels.

## 7. Asset Scope

3.1.17 may classify assets originating from:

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

## 8. Asset Identity

A criticality classification binds to:

- source_component.
- asset_type.
- source_asset_id.

The classification system does not replace the originating asset identity.

## 9. Deterministic Classification Identity

Criticality records use:

SEC-CRIT-<DETERMINISTIC-ID>

The deterministic identity is derived from:

- source_component.
- asset_type.
- source_asset_id.

One current canonical criticality record exists for each asset identity.

## 10. Criticality Levels

### Low

Loss or compromise of the asset would normally have limited security,
operational, business, or continuity consequences.

### Medium

Loss or compromise could cause meaningful disruption or security impact but
would not normally threaten core platform operation.

### High

Loss or compromise could materially affect platform security, important
customer or operational capabilities, significant data, or major business
functions.

### Critical

Loss, compromise, prolonged unavailability, or corruption could threaten core
platform security, major trust boundaries, essential platform operation,
high-value data, major business continuity, or other materially critical
LinkCraftor functions.

### Unclassified

No authoritative criticality decision has yet been established.

Unclassified must never be silently interpreted as Low.

## 11. Impact Evidence

3.1.17 may preserve optional impact evidence using the existing 1-5 impact
scale used elsewhere in the PSA.

Supported dimensions are:

- confidentiality_impact.
- integrity_impact.
- availability_impact.
- business_impact.
- operational_impact.

Each supplied dimension must be an integer from 1 through 5.

## 12. No Automatic Formula

Impact dimensions are evidence for classification.

They do not automatically calculate the authoritative criticality level.

This avoids incorrectly converting the Phase 2 risk-scoring formula into an
asset criticality formula.

## 13. Classification Status

Supported classification statuses are:

- classified.
- under-review.
- exception.
- unclassified.
- retired.

## 14. Classified State

A record with status classified, under-review, or exception must contain an
authoritative criticality level of:

- low.
- medium.
- high.
- critical.

## 15. Unclassified State

A record with status unclassified must use criticality_level unclassified.

Missing assessment must not automatically produce Low criticality.

## 16. Classification Basis

Every classification must preserve classification_basis.

The basis explains why the classification exists.

Examples may include:

- architecture assessment.
- business continuity assessment.
- security review.
- data-impact assessment.
- operational dependency assessment.
- owner-approved classification.
- migration assessment.

## 17. Classification Date

Each classification record must preserve classification_date.

## 18. Review Date

Each classification record must preserve review_date.

Criticality classifications must remain reviewable because asset importance
can change over time.

## 19. Reviewer Reference

reviewer_reference may identify the role, team, or authority that reviewed the
classification.

3.1.17 stores references only and does not create identities or permissions.

## 20. Source Inventory Boundary

Source inventories remain authoritative for their asset records.

3.1.17 remains authoritative only for security-wide asset criticality
classification.

Canonical policy identifier:

source-inventories-remain-authoritative

## 21. Critical Asset Query

3.1.17 must expose critical assets.

It should also support retrieval of High and Critical assets together for
security prioritization.

## 22. Unclassified Asset Query

3.1.17 must expose explicitly unclassified records.

Unclassified assets require later assessment rather than automatic downgrade.

## 23. Authorization Boundary

Asset criticality does not grant permissions.

Critical classification may influence future security controls but 3.1.17 does
not alter authorization.

## 24. Monitoring Boundary

PSA 3.1.18 Attack-Surface Monitoring owns continuous monitoring.

3.1.17 provides criticality metadata that 3.1.18 may later consume for
prioritization.

## 25. Removal Boundary

PSA 3.1.19 Unauthorized Asset Removal owns removal and remediation.

Criticality does not authorize automatic deletion.

3.1.17 never deletes assets.

## 26. Certification Boundary

PSA 3.1.20 Asset and Attack-Surface Certification owns final Phase 3
certification.

## 27. Vulnerability Boundary

Phase 26 Vulnerability, Patch & Exposure Management owns vulnerability
management.

Asset criticality may later influence vulnerability prioritization, but
3.1.17 does not perform vulnerability scoring.

## 28. Incident Boundary

Incident severity and asset criticality are related but distinct.

A critical asset does not mean every event affecting it is automatically a
critical incident.

## 29. Requirements

PSA 3.1.17 must:

- establish one authoritative asset criticality registry.
- preserve source inventories as asset authorities.
- reuse low, medium, high, and critical vocabulary.
- support unclassified fail-closed state.
- distinguish asset criticality from risk severity.
- distinguish asset criticality from data sensitivity.
- distinguish asset criticality from Internet exposure.
- distinguish asset criticality from ownership.
- support optional 1-5 impact evidence.
- never silently derive Low from missing assessment.
- never use likelihood-times-impact as the asset criticality formula.
- preserve classification evidence.
- preserve classification and review dates.
- expose critical assets.
- expose high and critical assets.
- expose unclassified assets.
- never mutate source assets.
- never grant authorization.
- integrate with the Central Architecture Registry.
- preserve 3.1.18 through 3.1.20 boundaries.

## 30. Completion Statement

PSA 3.1.17 establishes LinkCraftor's authoritative security-wide asset
criticality classification layer while reusing the canonical qualitative
security vocabulary and preserving strict boundaries with risk scoring, data
classification, ownership, exposure, authorization, monitoring, and
remediation.

## 31. Canonical Risk-Scoring Separation Policy

PSA 3.1.17 must never calculate asset criticality using the Phase 2 likelihood-times-impact risk formula.

Asset criticality is an independently governed asset classification. Phase 2
risk scoring remains authoritative for security-risk likelihood, impact,
scores, and risk severity.
