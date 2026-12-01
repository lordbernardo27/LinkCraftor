# UNIVERSAL DATA ARCHITECTURE — PLATFORM-WIDE DATA PRINCIPLES

Document ID: UDA-1.1.2
Architecture: Universal Data Architecture
Phase: 1 — Data Architecture Foundation
Status: ACTIVE
Version: 1.0

## 1. Canonical Truth Principle

Every important LinkCraftor entity or fact must have an explicitly defined authoritative source.

Caches, indexes, replicas, exports, analytical projections, materialized views, and derived datasets must not silently become competing sources of truth.

## 2. Stable Identity Principle

Canonical entities must use stable identifiers that remain valid across services, pipelines, migrations, integrations, and storage technologies.

Identifiers must not depend unnecessarily on mutable attributes such as names, labels, URLs, or display values.

## 3. Explicit Ownership Principle

Every canonical dataset must have an accountable owner.

Ownership must define who is responsible for:

- correctness
- schema evolution
- lifecycle
- quality
- availability
- governance
- recovery
- deprecation

## 4. Schema-First Principle

Persistent and materially reusable data must conform to documented schemas.

Schemas must define:

- field names
- field types
- required and optional fields
- nullability
- validation rules
- version
- compatibility expectations

## 5. Compatibility Principle

Data evolution must preserve backward and forward compatibility where required.

Breaking schema changes must be deliberate, versioned, migrated, tested, and documented.

## 6. Tenant and Workspace Isolation Principle

Tenant-owned and workspace-owned data must carry appropriate scope identifiers and must not cross isolation boundaries without an explicitly authorized architecture path.

Isolation applies to:

- primary stores
- caches
- indexes
- replicas
- derived data
- analytics
- logs
- exports
- backups

## 7. Data Minimization Principle

LinkCraftor must persist only data that has a defined operational, analytical, governance, security, recovery, or legal purpose.

Unnecessary persistent copies must be avoided.

## 8. Reconstructability Principle

Where a dataset can be safely regenerated from canonical sources, the architecture should prefer reconstructability over unnecessary permanent duplication.

The regeneration source, process, and dependencies must be documented.

## 9. Provenance Principle

Important data must be traceable to its origin.

Where applicable, LinkCraftor must be able to determine:

- source
- creator
- producing service
- producing job
- producing pipeline
- transformation
- input version
- schema version
- model or algorithm version
- timestamp

## 10. Lineage Principle

Data movement and transformation across LinkCraftor must be traceable from source to destination.

Critical datasets must support end-to-end lineage.

## 11. Immutability Where Appropriate Principle

Data representing historical facts, audit evidence, events, certifications, or immutable source artifacts should be append-only or otherwise protected from uncontrolled mutation.

## 12. Lifecycle Principle

Every persistent dataset must have a defined lifecycle.

The lifecycle must address:

- creation
- active use
- updates
- retention
- archival
- expiration
- secure deletion
- recovery

## 13. Data Quality Principle

Canonical and critical data must be validated for:

- accuracy
- completeness
- consistency
- integrity
- uniqueness
- validity
- freshness

Data-quality failures must be detectable and recoverable.

## 14. Separation of Canonical and Derived Data Principle

Canonical data and derived data must remain distinguishable.

Derived results must retain references to their source data and must not overwrite canonical data unless explicitly authorized.

## 15. Storage-Fit Principle

Storage technology must be chosen according to the data workload rather than convenience.

Different workloads may require:

- relational storage
- object storage
- document storage
- key-value storage
- search indexes
- vector storage
- graph storage
- analytical storage

No storage technology is automatically authoritative merely because it contains a copy of data.

## 16. Idempotency Principle

Repeatable data operations should be designed so that safe retries do not create duplicate or inconsistent results.

This principle applies especially to:

- imports
- jobs
- batch processing
- migrations
- synchronization
- event consumption
- recovery

## 17. Validation-at-Boundaries Principle

Data must be validated when crossing architectural boundaries.

This includes:

- API boundaries
- pipeline boundaries
- storage boundaries
- integration boundaries
- import boundaries
- export boundaries
- event boundaries

## 18. Failure-Safe Principle

Data operations must fail in a way that protects canonical integrity.

A processing failure must not silently corrupt or partially overwrite authoritative data.

## 19. Auditability Principle

Material data changes and privileged data operations must produce sufficient evidence for later review.

Audit evidence must identify who or what performed the action, what changed, and when.

## 20. Security Classification Principle

Data must carry or resolve to appropriate sensitivity and security classifications.

Canonical data metadata must integrate with PSA 3.1.7 — Security Data Asset Inventory where required.

## 21. Privacy-by-Architecture Principle

Personal and sensitive data must be identifiable so that access, retention, masking, deletion, and consent requirements can be enforced.

## 22. Portability Principle

Canonical data must not become unnecessarily locked to one implementation technology.

Where reasonable, schemas, identifiers, contracts, and exports should allow migration between storage or infrastructure technologies.

## 23. Observability Principle

Critical data systems must expose sufficient operational signals to determine:

- availability
- freshness
- integrity
- volume
- failures
- lag
- quality
- capacity

## 24. Recovery Principle

Critical canonical data must have a documented and tested recovery strategy.

Where data is not backed up because it is reconstructable, the reconstruction method must be validated.

## 25. Scalability Without Premature Complexity Principle

The UDA must support future large-scale growth without requiring LinkCraftor to deploy unnecessary enterprise-scale infrastructure before it is needed.

Architecture must preserve scalability while implementation remains proportional to current demand.

## 26. Controlled Duplication Principle

Data duplication is permitted only when it has a defined purpose, ownership, synchronization rule, lifecycle, and failure behavior.

Uncontrolled duplication is prohibited.

## 27. Explicit Derived-State Principle

Scores, rankings, recommendations, embeddings, classifications, aggregates, and other computed results must be identifiable as derived state.

Their source inputs and derivation version should be recoverable where required.

## 28. Environment Isolation Principle

Development, testing, staging, and production data environments must remain appropriately isolated.

Production customer data must not be copied into non-production environments without governed authorization and protection.

## 29. Migration Safety Principle

Changes to canonical stores or schemas must use controlled migration procedures that include validation, reconciliation, rollback planning, and evidence.

## 30. Architecture Consistency Principle

All LinkCraftor systems that persist or materially reuse data must follow these UDA principles unless an approved architecture exception exists.

No individual subsystem may silently redefine these principles for its own convenience.

## Certification Requirement

UDA Phase 1.1.2 is complete only when:

- these principles are stored in the canonical UDA architecture location
- the principles do not conflict with the UDA Charter
- canonical truth, identity, ownership, schema, isolation, lineage, lifecycle, quality, recovery, and security integration are explicitly covered
- the principles are version controlled in the LinkCraftor repository

