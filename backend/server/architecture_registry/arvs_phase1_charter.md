# LinkCraftor Architecture Registry & Versioning System

Status: Phase 1 charter frozen (design scope only); implementation and production certification remain pending.

## 1.1 Canonical name

LinkCraftor Architecture Registry & Versioning System (ARVS) is the umbrella system name. The existing LinkCraftor Central Architecture Registry retains its name and identity. ARVS extends that existing foundation; it does not establish a competing registry.

## 1.2 Architecture-version authority

ARVS governs the recorded identity, proposal, approval, activation, supersession, and history of LinkCraftor architecture versions. This charter defines the intended authority; it does not certify that every enforcement mechanism is implemented.

## 1.3 Registry source-of-truth scope

The Central Architecture Registry holds canonical architecture identities, locations, owners, registered dependencies, governed version status, and references to approvals, migrations, and certification. Git remains the code-history source; UDA governs data stores and schemas; URRS governs executable registrations; Deployment reports what is running. Disagreements require investigation, not silent rewriting.

## 1.4 Versioning lifecycle boundary

Versioning governs how a registered architecture moves from a proposed change through review, required migration, verification, approval, activation, and historical preservation. The existing ArchitectureChangeClassificationEngine assesses proposed changes; it does not itself approve, migrate, deploy, or activate versions. Its present capabilities must be verified and reused where appropriate.

## 1.5 Ownership and governance

The LinkCraftor Platform Owner is accountable for ARVS governance and retains final approval authority where the applicable change policy requires owner approval.

Authorized engineers or architecture maintainers may propose changes, maintain implementation records, and submit evidence. Their work does not constitute owner approval.

Security-significant changes must follow the applicable Security Architecture and SARB review requirements. SARB review does not replace Platform Owner approval where that approval is required.

The identity, role, decision, justification, and time of each governed action must be recorded. Permissions and separation-of-duties enforcement are implemented in their designated later phases; this charter alone does not claim they are operational.

## 1.6 Boundaries with other LinkCraftor systems

ARVS governs architecture identity and version lifecycle. It connects to other systems without taking over their responsibilities.

- UDA governs data storage, schemas, and lineage; ARVS references their governed versions.
- URRS owns executable job and handler registrations; ARVS records their architecture-version references.
- Universal Runtime executes registered jobs; ARVS does not execute pipeline work.
- Universal Coordination Framework orchestrates workflows; ARVS retains architecture-version state.
- Deployment reports released artifacts and environments; ARVS checks them against approved versions.
- Monitoring and Observability reports health and version mismatches.
- SupportOps manages incidents; ARVS links the relevant versions and evidence.
- Owner Control Tower displays ARVS records and authorized decisions; it does not directly edit Registry storage.

These boundaries do not claim that the integrations are operational. Integration requires implementation and verification in its designated phase.

## 1.7 Product business logic boundary

ARVS records and governs architectures; it does not perform customer-product operations.

It must not extract phrases, select links, process documents, publish content, calculate customer charges, or execute product pipelines.

ARVS may reference those systems and their architecture versions without replacing their implementation or operational authority.

## 1.8 Pre-launch operating model

Before launch, ARVS uses a governed process built around the existing Central Architecture Registry. Later automation must not be assumed operational before it is implemented and tested.

- Registration: an authorized maintainer records an architecture through an approved Registry operation.
- Proposal: a material change receives a traceable change record and proposed version.
- Classification: the existing classifier assesses PATCH, MINOR, or MAJOR and flags applicable review and migration requirements.
- Review: required reviewers and the Platform Owner, where applicable, record their decisions.
- Migration: a required migration is planned, approved, executed, and evidenced before activation.
- Verification: tests and certification evidence are linked to the exact proposed version.
- Activation: an authorized operation makes the verified version active and preserves its predecessor.
- Rollback: a failed change follows an authorized, evidenced recovery decision.

No change is silently approved or activated. Manual operation remains valid until later automation is implemented and certified.

## Phase 1 Integration Gate

IG-1: This charter is non-executable. Its relevant integration is with the existing LinkCraftor Central Architecture Registry.

IG-2: The target is backend/server/architecture_registry/architecture_registry.json, accessed through the approved Registry service. At Phase 1 inspection, the only architecture record was platform-security-architecture.

IG-3: ARVS must receive its own architecture identity; this charter must be linked as its component. It must not be added as a component of Platform Security Architecture.

IG-4: Registry registration is explicitly deferred to Phase 8, Architecture Registration and Intake, where identity, schema validation, and registration rules are implemented and verified. No Registry link is claimed operational in Phase 1.

IG-5: URRS and Universal Runtime registration are not applicable to this non-executable charter. Future executable ARVS jobs require separate registration and Runtime integration.

IG-6: Evidence consists of the Phase 1 charter validation and the read-only inventory of the existing Central Architecture Registry.

IG-7: Phase 1 charter verified and frozen at design scope. Registry self-registration remains explicitly deferred to Phase 8.
