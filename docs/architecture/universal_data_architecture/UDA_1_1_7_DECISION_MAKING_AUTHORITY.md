# UDA 1.1.7 — DATA ARCHITECTURE DECISION-MAKING AUTHORITY

Document ID: UDA-1.1.7
Architecture: Universal Data Architecture
Phase: 1 — Data Architecture Foundation
Version: 1.0
Status: ACTIVE — POLICY BASELINE

## 1. Purpose

Establish accountability, decision authority,
review requirements, approval responsibilities,
and evidence requirements for LinkCraftor
Universal Data Architecture decisions.

UDA governance must remain consistent with
the existing Architecture Registry and
Versioning System (ARVS).

## 2. Governing Authority

The LinkCraftor Platform Owner retains final
approval authority for UDA decisions where
the applicable change policy requires
Platform Owner approval.

UDA does not create a competing architecture
approval body or override the existing ARVS
governance framework.

## 3. Platform Owner Responsibilities

The Platform Owner is accountable for
major UDA architectural decisions.

These include approving, where required:

- New canonical data ownership models
- Major persistent-store architecture changes
- Canonical source-of-truth transfers
- Material data lifecycle policy changes
- Store consolidation or decommissioning
- Major data governance exceptions
- Cross-architecture changes
- Production-impacting architectural migrations

Approval must be explicit and recorded.

Documentation, implementation, or technical
verification alone does not constitute
Platform Owner approval.

## 4. Engineering and Architecture Maintainers

Authorized engineers and architecture
maintainers may:

- Identify architectural problems
- Propose architectural changes
- Perform technical investigations
- Produce impact assessments
- Prepare migration plans
- Implement approved changes
- Execute authorized verification
- Submit certification evidence

Their technical work does not independently
constitute Platform Owner approval when
such approval is required.

## 5. Domain Authority Preservation

Existing domain owners retain responsibility
for their respective technical contracts.

Universal Runtime:
Execution, job, worker, queue, and runtime
persistence responsibilities.

Universal Coordination:
Coordination contracts and state.

Content Systems:
Approved content and document ownership.

Semantic Intelligence:
Approved semantic data responsibilities.

Platform Security Architecture:
Security controls, classification,
risk assessment, and security review.

ARVS:
Architectural registration, versioning,
and governed change lifecycle.

UDA:
Data classification, persistence governance,
source-of-truth metadata, data ownership
relationships, and lifecycle policy.

UDA approval does not automatically authorize
a change that violates another domain's
established technical or security controls.

## 6. Security Review Authority

Security-significant UDA changes must follow
the applicable Security Architecture and
Security Architecture Review Board (SARB)
review requirements.

SARB review does not replace Platform Owner
approval where Owner approval is required.

UDA must not bypass established
security authorization requirements.

## 7. Decision Categories

UDA decisions are categorized as:

ROUTINE:
Documentation clarification or nonmaterial
metadata correction with no change to
authoritative ownership or production behavior.

MATERIAL:
Changes to approved storage boundaries,
schemas, retention policy, data ownership,
data movement, or producer-consumer contracts.

CRITICAL:
Changes affecting canonical authority,
security-sensitive data, cross-tenant isolation,
irreversible deletion, major migrations,
or production recovery capabilities.

The exact approval requirements for each
category must be defined through applicable
ARVS and domain governance policies.

Classification alone does not grant
permission to execute a change.

## 8. Decision Lifecycle

The governing lifecycle is:

1. Proposal
2. Classification
3. Impact assessment
4. Required domain review
5. Security review when applicable
6. Required Platform Owner approval
7. Authorized implementation
8. Verification and certification
9. Activation when authorized
10. Historical preservation

The existing ARVS lifecycle must be reused
where applicable.

No implementation step may be interpreted
as automatic approval or activation.

## 9. Decision Evidence Contract

Every governed UDA decision must identify:

- Decision identifier
- Architecture and affected components
- Proposed change
- Decision classification
- Requesting actor
- Responsible technical reviewer
- Required approval authority
- Security review where applicable
- Affected data assets and stores
- Producer-consumer impact
- Workspace and tenant impact
- Runtime and Coordination impact
- Migration and rollback requirements
- Supporting verification evidence
- Approval or rejection outcome
- Decision justification
- Actor identity and role
- Decision timestamp
- Implementation and activation status

Evidence must be preserved through
approved architecture governance mechanisms.

## 10. Existing ARVS Integration

The existing ARVS Phase 1 Charter
establishes Platform Owner accountability,
engineering proposal responsibilities,
security review obligations, and
decision evidence requirements.

The existing ARVS Phase 2 Taxonomy
identifies two currently persisted levels:

1. Architecture-level record
2. Component nested within an architecture

Nested components do not currently have
independent approval or activation lifecycles.

UDA must not assume such capabilities
already exist.

Any future ARVS extension requires
separate schema, implementation,
migration, and verification work.

## 11. Automated Data Store Registration

UDA Phase 5.2 will govern automatic
data-store discovery, registration,
classification, and change detection.

Automated registration must not be treated
as automatic approval of a material
architectural change.

A newly detected data store may require
review, correction, or escalation.

Automated governance must preserve
existing ARVS approval boundaries.

## 12. Owner Control Tower Integration

The Owner Control Tower may present:

- Pending architecture decisions
- Review and approval status
- Unresolved ownership conflicts
- Store governance exceptions
- Certification evidence
- Security review requirements
- Decision history

The Owner Control Tower must consume
governed architecture information.

It must not bypass ARVS, Security,
Runtime, or Coordination authority.

## 13. Prohibited Actions

UDA documentation does not authorize:

- Unapproved production migrations
- Destruction of canonical data
- Transfer of source-of-truth ownership
- Creation of competing Runtime systems
- Creation of competing Coordination systems
- Bypassing security authorization
- Inventing approval evidence
- Treating proposed changes as activated
- Treating technical tests as Owner approval

## 14. Implementation Status

This document establishes policy only.

Existing ARVS permission enforcement,
separation-of-duties controls,
approval workflows, and activation gates
must be assessed in their designated
implementation phases.

This document does not certify
that such enforcement is operational.

## 15. Certification Requirements

UDA 1.1.7 policy-baseline certification requires:

- Platform Owner authority documented
- Engineering responsibilities documented
- Domain authority boundaries preserved
- Security review obligations documented
- Decision categories defined
- Decision lifecycle documented
- Decision evidence contract defined
- Existing ARVS governance reused
- Current ARVS registration limits recorded
- Phase 5.2 automation boundary documented
- Owner Control Tower boundary defined
- Prohibited actions documented
- Implementation limitations disclosed
- No production permissions modified
- Governing document verified and staged in Git

## 16. Governing Statement

UDA governs data architecture decisions
through existing LinkCraftor architectural
accountability and approval structures.

The Platform Owner retains required
final approval authority.

Engineering supplies implementation
and technical evidence.

Security and other domain authorities
retain their applicable controls.

Architectural documentation does not
itself grant operational permissions.
