# LinkCraftor — Unauthorized Asset Removal

## Document Control

Architecture ID: platform-security-architecture
Phase: PSA 3.1.19
Component: Unauthorized Asset Removal
Version: 1.0.0
Status: Implementation Contract

## 1. Purpose

PSA 3.1.19 governs the identification, investigation,
authorization, execution evidence, verification, and closure
of unauthorized-asset remediation cases.

This is a governance and evidence component.

It is not a destructive execution engine.

## 2. Canonical Authority

3.1.19 owns the remediation-case lifecycle.

It does not own:

- asset discovery.
- cloud inventory.
- API inventory.
- shadow infrastructure detection.
- shadow API detection.
- attack-surface monitoring.
- security exception approvals.
- risk acceptance approvals.
- production infrastructure execution.

Source inventories remain authoritative.

## 3. Finding Classification

The following conditions are distinct:

- shadow.
- unauthorized.
- not approved.
- unmanaged.
- exposed.
- deprecated.
- orphaned.
- unknown.

A shadow finding is not automatically unauthorized.

An exposed asset is not automatically unauthorized.

A monitoring removal event does not authorize deletion.

Incomplete evidence must remain visible for investigation.

## 4. Canonical Case Identity

Remediation cases use a deterministic identifier:

SEC-UAR-<DETERMINISTIC-ID>

The identity is derived from the authoritative source,
source asset identity, and remediation case type.

An existing open case must not be silently duplicated.

## 5. Case Fields

Each remediation case must identify:

- remediation_case_id.
- architecture_id.
- component_id.
- source_component.
- source_asset_id.
- asset_type.
- finding_reference.
- finding_evidence.
- reason.
- requested_by.
- requested_at.
- case_status.
- proposed_action.
- affected_environment.
- asset_owner_reference.
- control_owner_reference.
- risk_reference.
- exception_reference, if applicable.
- risk_acceptance_reference, if applicable.
- operational_authorization_reference.
- operational_approver.
- operational_approval_evidence.
- execution_authority.
- execution_reference.
- execution_evidence.
- verification_authority.
- verification_evidence.
- closure_evidence.

Sensitive credentials and secrets must never be placed
in remediation evidence.

## 6. Lifecycle

Canonical case statuses:

- requested.
- under-investigation.
- awaiting-authorization.
- authorized.
- execution-reported.
- verification-pending.
- verified.
- closed.
- rejected.
- cancelled.
- deferred-under-exception.

Transitions must be governed and auditable.

No case may advance merely because a caller supplies
a desired final status.

## 7. Request Boundary

A remediation request is not an approval.

The requester must provide identifiable evidence.

Unknown source authority or asset identity must fail closed.

## 8. Investigation Boundary

Investigation must establish whether the asset is:

- known and authorized.
- known but unauthorized.
- shadow and potentially unauthorized.
- approved under an active exception.
- misclassified.
- no longer present.
- still unresolved.

Investigation results must preserve their evidence.

## 9. Ownership Boundary

PSA 3.1.16 owns asset ownership assignment.

Existing Security Control Ownership Registry records
remain authoritative for security control ownership.

3.1.19 may reference and verify ownership records.

It does not create new asset owners.

## 10. Exception Governance

Security Exception Registry is the authoritative
operational source for recorded security exceptions.

A referenced exception must be looked up by ID.

An exception ID prefix alone is never sufficient proof.

Relevant checks include:

- existence.
- applicable scope.
- approved status.
- expiration.
- related security control.
- affected environment.
- current validity.

Missing, invalid, revoked, rejected, or expired
exceptions must fail closed.

Exception approval permits only the approved deviation.

Exception approval is not deletion authorization.

## 11. Risk Acceptance Governance

Security Risk Acceptance Workflow remains authoritative
for formally accepted risks.

A referenced acceptance must be looked up by ID.

Checks must include current approval status,
expiration, and applicability to the risk.

Risk acceptance is not deletion authorization.

## 12. Separation of Duties

The requester must not automatically become approver.

The implementer must not approve their own destructive action.

High-risk and critical actions require the appropriate
independent governance and operational approval.

An unverified approval claim must fail closed.

## 13. Operational Authorization

Before recording an action as authorized, 3.1.19
must require independently verifiable evidence
of approval from the responsible operational authority.

A free-text approval reference or caller-provided
boolean is not sufficient by itself.

If an authoritative approval-verification integration
is unavailable, the case must remain awaiting-authorization.

3.1.19 does not issue deletion permissions.

## 14. Execution Boundary

3.1.19 never directly executes:

- AWS resource destruction.
- Terraform destroy.
- Kubernetes resource deletion.
- FastAPI route removal.
- production database deletion.
- certificate revocation.
- domain or DNS deletion.
- identity account termination.

Execution remains with separately approved operational
systems and their access-control authorities.

## 15. Execution Evidence

A case may record externally supplied execution evidence.

Evidence must identify:

- execution authority.
- authorized change reference.
- affected asset.
- action performed.
- execution timestamp.
- result.
- corroborating evidence.

Execution claims must not be treated as verified removal.

## 16. Independent Verification

Removal completion requires verification evidence
from an appropriate independent authority.

Verification must establish the actual resulting
asset state using authoritative evidence.

An execution report alone cannot close the case.

## 17. Closure Rule

A case can be closed only after:

- required authorization was verified.
- execution evidence was recorded.
- independent verification was completed.
- closure evidence was recorded.

Rejection, cancellation, and deferral remain
distinct from successfully verified remediation.

## 18. Auditability

Every material lifecycle transition must record:

- previous status.
- new status.
- actor reference.
- action timestamp.
- reason.
- supporting evidence reference.

Audit history must not be silently rewritten.

## 19. Fail-Closed Requirements

3.1.19 must never:

- infer authorization from a finding.
- infer authorization from asset ownership.
- infer deletion permission from a security exception.
- infer deletion permission from risk acceptance.
- execute removal using unverified evidence.
- close a case without verification evidence.
- interpret a missing asset store as proof of removal.
- accept unverified operational approvals.

## 20. Monitoring Integration

PSA 3.1.18 provides monitoring observations.

Monitoring events are evidence, not execution commands.

3.1.19 must never mutate 3.1.18 monitoring history
as a side effect of creating a remediation case.

## 21. Runtime and Coordination Boundary

3.1.19 does not register itself with Universal Runtime
or Universal Coordination during this PSA implementation.

Full Runtime and Coordination integration remains
a separate governed project.

## 22. Telemetry and Control Tower

Existing Security Evidence Telemetry and Owner Security
Control Tower components may consume remediation
case evidence through approved integrations.

3.1.19 does not duplicate these capabilities.

## 23. Certification Boundary

PSA 3.1.20 Asset and Attack-Surface Certification
owns the final Phase 3 certification.

3.1.19 supplies verified remediation-governance
evidence to that certification.

## 24. Implementation Requirements

The Python remediation registry must implement:

- deterministic SEC-UAR case identity.
- persistent cases.
- evidence-preserving lifecycle.
- strict transition validation.
- source attribution.
- ownership references.
- exception lookup when applicable.
- risk acceptance lookup when applicable.
- fail-closed authorization.
- separation-of-duties checks.
- external execution evidence recording.
- independent verification evidence.
- controlled case closure.
- immutable historical transition records.
- no infrastructure deletion functions.
- no FastAPI route mutation.
- no Universal Runtime registration.
- Central Architecture Registry integration.

## 25. Integration Status

Required now:

- canonical remediation case registry.
- existing security governance reference contracts.
- source authority separation.
- Central Architecture Registry registration.

Deferred:

- external operational approval-verification adapters.
- actual infrastructure deletion adapters.
- managed execution workflows.
- Universal Runtime and Coordination integration.
- automated security telemetry publishing.

Until operational approval verification is integrated,
the registry must not advance a case into execution
based solely on self-asserted approval.

## 26. Completion Condition

PSA 3.1.19 may be certified only when its implementation
passes deterministic governance and fail-closed tests.

Creating this architecture document alone does not
certify the component.
