# LinkCraftor Shadow Infrastructure Detection

## Document Control

Architecture: Platform Security Architecture
Phase: 3 - Asset Inventory & Attack-Surface Management
Component: 3.1.14 Shadow Infrastructure Detection
Version: 1.0.0
Status: Active Security Architecture
Architecture ID: platform-security-architecture

## 1. Purpose

PSA 3.1.14 detects infrastructure that is observed in the real environment
but is not represented in the canonical LinkCraftor Cloud Resource Inventory.

It provides deterministic security reconciliation.

It does not itself discover AWS resources, execute Terraform, mutate cloud
resources, or repair Terraform state.

## 2. Shadow Infrastructure Definition

Shadow infrastructure means an observed infrastructure resource that cannot
be matched to an authoritative canonical resource record.

A resource is not considered shadow merely because it is:

- unauthorized.
- not approved.
- unmanaged.
- discovered.
- legacy.
- temporary.
- externally managed.

Those states may coexist with a known canonical asset.

## 3. Canonical Authority

PSA 3.1.3 Cloud Resource Inventory remains authoritative for registered cloud
resources.

PSA 3.1.14 does not replace or mutate PSA 3.1.3.

## 4. Observed-State Authority

Observed infrastructure evidence must come from an approved external discovery
authority.

Possible future sources include:

- Terraform plan or refresh.
- AWS inventory APIs.
- AWS Config.
- organization-level cloud inventory.
- approved infrastructure discovery tooling.

PSA 3.1.14 does not implement those external collection systems.

## 5. Terraform Governance Boundary

Terraform drift, import and existing-resource governance remains authoritative
for Terraform state and reconciliation decisions.

3.1.14 consumes observed evidence but does not:

- run terraform plan.
- run terraform show.
- run terraform import.
- run terraform state rm.
- run terraform state mv.
- modify Terraform configuration.
- destroy AWS resources.

## 6. Detection Model

The detector compares:

Observed Resource Identity

against:

Canonical Cloud Resource Identity

The canonical identity includes:

- provider.
- provider resource identity.
- provider resource type.
- environment when known.

A positive canonical match means the resource is known.

No canonical match produces a shadow-infrastructure finding.

## 7. Deterministic Finding Identity

Findings use:

SEC-SHADOW-INFRA-<DETERMINISTIC-ID>

The finding ID is derived from stable observed-resource identity.

## 8. Finding Status

Supported finding states are:

- detected.
- confirmed.
- under-review.
- authorized-exception.
- reconciled.
- false-positive.
- retired.

## 9. Fail-Closed Rule

Unknown ownership, environment, provider identity, account, region or
resource identity must not trigger automatic destruction.

Uncertain resources remain visible for investigation.

## 10. Unauthorized Resource Boundary

Unauthorized does not mean shadow.

A resource can be present in the canonical inventory and still have status
unauthorized.

That remains an authorization/governance condition.

## 11. Not-Approved Resource Boundary

Not-approved does not mean shadow.

A registered resource may be known but violate the approved cloud-service
portfolio.

That remains a portfolio-governance condition.

## 12. Unmanaged Resource Boundary

Unmanaged does not automatically mean shadow.

A resource may intentionally be managed outside Terraform while remaining
registered in the canonical inventory.

## 13. Drift Boundary

Terraform drift means live state differs from Terraform-managed intended state.

Shadow infrastructure means observed infrastructure is absent from the
canonical security inventory.

These are related but distinct conditions.

## 14. Shadow API Boundary

PSA 3.1.15 Shadow API Detection owns unknown or unregistered API detection.

PSA 3.1.14 owns infrastructure-resource reconciliation.

## 15. Ownership Boundary

PSA 3.1.16 Asset Ownership Assignment owns authoritative ownership assignment.

3.1.14 may preserve observed ownership evidence but does not establish final
ownership authority.

## 16. Criticality Boundary

PSA 3.1.17 Asset Criticality Classification owns criticality.

## 17. Monitoring Boundary

PSA 3.1.18 Attack-Surface Monitoring owns continuous monitoring.

3.1.14 establishes deterministic shadow-infrastructure detection semantics.

## 18. Removal Boundary

PSA 3.1.19 Unauthorized Asset Removal owns remediation or removal.

3.1.14 never deletes cloud resources.

## 19. Certification Boundary

PSA 3.1.20 Asset and Attack-Surface Certification owns final certification.

## 20. Current Operational State

Automated AWS/Terraform discovery execution is not implemented by 3.1.14.

The component is ready to consume observed infrastructure evidence when an
approved discovery authority supplies it.

No observed records means no shadow findings have been generated.

It does not prove that no shadow infrastructure exists.

## 21. Requirements

PSA 3.1.14 must:

- preserve PSA 3.1.3 as canonical cloud-resource authority.
- accept observed resource evidence.
- compare observed resources with canonical resources.
- create deterministic SEC-SHADOW-INFRA findings.
- classify canonical matches as known.
- classify unmatched observed resources as shadow candidates.
- preserve provider identity.
- preserve provider resource identity.
- preserve account and region evidence when supplied.
- preserve environment evidence when supplied.
- fail closed on incomplete evidence.
- never execute Terraform.
- never call cloud mutation operations.
- never automatically destroy resources.
- distinguish shadow from unauthorized.
- distinguish shadow from not-approved.
- distinguish shadow from unmanaged.
- distinguish shadow from Terraform drift.
- persist findings.
- integrate with the Central Architecture Registry.
- preserve 3.1.15 through 3.1.20 boundaries.

## 22. Completion Statement

PSA 3.1.14 establishes LinkCraftor's deterministic security reconciliation
layer for identifying observed infrastructure that is absent from the canonical
cloud-resource inventory without duplicating Terraform or cloud-provider
execution authorities.
