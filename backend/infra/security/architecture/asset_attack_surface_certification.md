# LinkCraftor Asset and Attack-Surface Certification

## Document Control

- Architecture: Platform Security Architecture
- Component: 3.1.20 Asset and Attack-Surface Certification
- Version: 1.0.0
- Status: Certification Architecture ? Implementation Pending
- Classification: Internal Security Architecture
- Canonical Path: backend/infra/security/architecture/asset_attack_surface_certification.md

## 1. Purpose

Define evidence-based certification of the LinkCraftor Phase 3
Asset Inventory and Attack-Surface Management architecture.

Certification must not be inferred from component registration,
document existence, imported Python modules, or empty source registries.

## 2. Certification Scope

The assessment covers PSA components 3.1.1 through 3.1.19:

- 3.1.1 Hardware Asset Inventory
- 3.1.2 Software Asset Inventory
- 3.1.3 Cloud Resource Inventory
- 3.1.4 Application Inventory
- 3.1.5 Service and Microservice Inventory
- 3.1.6 API Inventory
- 3.1.7 Data Asset Inventory
- 3.1.8 Identity Inventory
- 3.1.9 Domain and Subdomain Inventory
- 3.1.10 Certificate Inventory
- 3.1.11 Third-Party Integration Inventory
- 3.1.12 Open-Source Component Inventory
- 3.1.13 Internet-Exposed Asset Discovery
- 3.1.14 Shadow Infrastructure Detection
- 3.1.15 Shadow API Detection
- 3.1.16 Asset Ownership Assignment
- 3.1.17 Asset Criticality Classification
- 3.1.18 Attack-Surface Monitoring
- 3.1.19 Unauthorized Asset Removal

Component 3.1.20 is the certifier, not an additional source
inventory to be counted among these nineteen assessed components.

## 3. Authoritative Source Boundaries

Each asset inventory and detection service retains its existing
canonical authority.

The certification service is a read-only governance evaluator.

It must not:
- Create or modify inventory findings.
- Invent asset ownership or classification.
- Change risk or exception approvals.
- Delete, disable, or mutate cloud resources.
- Authorize remediation execution.
- Replace identity, runtime, or coordination authorities.

## 4. Mandatory Certification Preconditions

The certifier must verify:

1. The Platform Security Architecture exists.
2. The architecture version is known.
3. Exactly one registration exists for each required component.
4. Each component has a valid canonical document reference.
5. Mandatory implementation or evidence contracts are identifiable.
6. Required evidence is accessible and attributable to its component.
7. Certification findings are evaluated rather than suppressed.
8. Scope limitations and deferred operational integrations are explicit.

A missing mandatory precondition must fail closed.

## 5. Evidence Assessment

Evidence may include:

- Canonical architecture documents and version metadata.
- Registry and source-store contracts.
- Schema and structural validation results.
- Deterministic isolated regression results.
- Cross-component consistency checks.
- Source authority and provenance verification.
- Governance, exception, risk, and ownership evidence.
- Existing qualified certification records.
- Explicitly recorded unresolved findings and limitations.

An empty source store is not proof that an asset inventory,
monitor, discovery engine, or remediation system has operated
successfully in production.

Evidence must be traceable, reproducible where practical,
associated with the correct component, and dated where relevant.

## 5A. Evidence Classification Contract

### Evidence States

Each assessed component must receive an explicit evidence state:

1. evidence-verified
   Authoritative evidence has been independently corroborated
   within a defined and recorded assessment scope.

2. structure-verified-operation-unverified
   The stored schema and identity are valid, but the current
   assessment has not demonstrated operational completeness.

3. source-evidence-missing
   Mandatory source evidence is absent or cannot be located.

4. evidence-inconsistent
   Source identity, schema, record structure, provenance,
   or corroborated evidence contradicts the required contract.

5. evidence-stale-or-unknown
   Evidence freshness cannot be established, timestamps are
   invalid, or the evidence is outside an approved review period.

6. qualified-scope-verified
   A component has an independently established, explicitly
   limited qualification that must not be expanded.

7. execution-evidence-unverified
   A component requiring execution evidence has no valid
   completed-run evidence, or such evidence was not verified.

### Decision Rules

- Valid JSON is evidence of structure only.
- Empty collections do not establish success or failure by
  themselves; the component-specific evidence contract decides.
- Populated collections do not establish source authority.
- Prior terminal output is not automatically persistent,
  reproducible certification evidence.
- The absence of a monitoring run must not be interpreted as
  zero security findings.
- Unverified evidence must not be promoted to evidence-verified.
- Mandatory missing, inconsistent, or stale evidence must
  prevent unconditional certification.
- Qualified component evidence remains limited to its
  explicitly approved scope.
- Certification decisions require independent review and
  approval evidence where the architecture requires them.

### Phase 3 Baseline Interpretation

- Components 3.1.1 through 3.1.11 and 3.1.13 through 3.1.17
  initially have structurally valid but empty primary stores.
- Component 3.1.12 has 161 stored dependency records; a
  prior comparison matched the three identified manifests.
  That comparison must be reproducibly re-evaluated before
  certification relies on it.
- Component 3.1.18 has not established an initialized run
  in the inspected baseline; runtime monitoring coverage
  must not be presumed.
- Component 3.1.19 is qualified only for non-destructive
  investigation and governance.

The baseline is observational, not a certification decision.
Future evaluations must read the current authoritative evidence
rather than rely on these historical counts.

## 6. Cross-Component Verification

The assessment must inspect:

- Inventory references and canonical source relationships.
- Asset identity consistency across inventories.
- Discovered versus registered infrastructure and APIs.
- Source evidence carried into monitoring and remediation.
- Asset ownership and criticality relationships.
- Governance and risk references to relevant assets.
- Prevention of unsupported execution authority.
- Preservation of upstream operational authority boundaries.

Checks must distinguish demonstrated integration from
documented architectural intent.

## 7. Certification Status Model

Permitted decisions are:

- assessment-incomplete
- certified
- conditionally-certified
- certification-blocked

A certified decision requires all mandatory evidence and checks
to pass, no unresolved critical blockers, and all required
independent approvals to be established.

A conditionally-certified decision requires no critical blockers;
explicit residual conditions, assigned owners, remediation dates,
and approved exceptions where required.

Certification is blocked by missing mandatory evidence,
critical unresolved findings, unverified required components,
or contradictory security authority.

Assessment incomplete grants no approval.

## 8. Qualified Component Boundaries

Component 3.1.19 currently has a qualified certification
limited to non-destructive investigation and governance.

That qualification does not establish:

- Authenticated operational approval.
- Executable asset deletion.
- Cryptographic audit tamper resistance.
- Production security or deployment certification.

The Phase 3 decision must retain those limitations and may
not silently broaden component 3.1.19's certified scope.

## 9. Findings and Corrective Actions

Each finding should identify:

- Finding identifier and affected component.
- Severity and description.
- Supporting evidence and source.
- Accountable owner.
- Proposed correction.
- Target remediation date.
- Current status.
- Related approved exception or technical debt, if applicable.
- Closure evidence and reviewer decision.

Unknown ownership or missing mandatory closure evidence must
not be silently replaced by inferred values.

## 10. Independent Review and Decision

Assessment, independent review, and approval are distinct.

Caller-supplied identity strings alone do not establish
authenticated separation of duties.

Until a trusted identity and approval authority is integrated,
the evaluator may produce assessment results but must not
fabricate independently approved certification.

The certification decision and scope must be explicit.

## 11. Certification Record

A certification record must include:

- Unique certification identifier.
- Architecture ID and version.
- Assessed component IDs and scope.
- Evaluation timestamp and evidence references.
- Individual checks and results.
- Findings, exceptions, technical debt, and conditions.
- Assessor, reviewer, and approver evidence where required.
- Decision status and rationale.
- Known limitations and deferred controls.
- Review or expiration date.
- Recertification triggers.
- Production security certification flag.

Missing required record evidence must prevent false
certification claims.

## 12. Certification Engine Contract

The planned engine must expose:

- evaluate(): read-only assessment with explainable checks.
- write(): explicit persistence of a completed assessment result.

Evaluation must not mutate source inventories or the
Central Architecture Registry.

Persistence must use controlled writes and must preserve
failed or incomplete assessment outcomes without converting
them to successful certifications.

Tests must use isolated data and cover missing registrations,
missing evidence, invalid authority, critical findings,
scope limitations, and successful structural checks.

## 13. Central Architecture Registry Relationship

3.1.20 must be registered once under the existing
platform-security-architecture record.

Do not create a duplicate parent architecture.

Do not change the parent architecture certification state
until the final Phase 3 decision is supported and approved.

## 14. Certification Drift and Recertification

Material changes to architecture version, component source
contracts, evidence requirements, trusted authorities,
critical findings, or certification scope must trigger review.

Expired, superseded, revoked, or materially stale evidence
cannot be silently reused as current certification evidence.

## 15. Integration Boundary

Central Architecture Registry registration and package
discovery are in scope.

Operational asset deletion, authenticated identity and approval
adapters, protected audit infrastructure, and full Universal
Runtime/Coordination registration are separate later work.

No deferred integration is represented as completed.

## 16. Completion Criteria

3.1.20 is complete only when:

1. Its architecture contract is verified.
2. The assessment engine is implemented and tested.
3. Evidence requirements are evaluated component by component.
4. Cross-component controls are independently checked.
5. Findings and limitations are reconciled.
6. Central registration and package exports are verified.
7. Regression tests pass.
8. A supportable and explicitly scoped certification
   decision is recorded.

Until then, Phase 3 remains in progress.
