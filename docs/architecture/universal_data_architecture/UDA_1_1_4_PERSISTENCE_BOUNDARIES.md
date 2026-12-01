# UDA 1.1.4 — PERSISTENT DATA VS PROCESSING-STATE BOUNDARIES

Document ID: UDA-1.1.4
Architecture: Universal Data Architecture
Phase: 1 — Data Architecture Foundation
Version: 1.0
Status: ACTIVE

## 1. Purpose

Define the boundaries between persistent business data,
durable operational state, derived operational projections,
and transient processing state across LinkCraftor.

These are persistence responsibilities, not replacements
for the seven UDA data categories defined in UDA 1.1.3.

## 2. Canonical Business and Content Data

Canonical business and content data represents authoritative
platform entities, documents, and content.

Verified architectural examples:

- UUCD: structured document record
- UABS: exact persisted article body

Canonical content must preserve identity, integrity,
ownership, workspace scope, and governed lifecycle.

## 3. Durable Operational State

Durable operational state supports execution continuity,
recovery, auditability, and coordination.

It may include:

- Persisted job records
- Queue membership
- Job lifecycle state
- Worker lease state
- Recovery checkpoints
- Runtime transition history
- Durable coordination state

Durable operational state must not be treated as disposable
merely because it supports processing.

Existing Runtime and Orchestration systems retain
their established persistence authority.

## 4. Derived Operational Projections

Operational projections provide views of execution state.

Examples may include:

- Progress percentages
- Execution summaries
- Dashboard read models
- Aggregated job statistics

Each projection must declare:

- Authoritative source
- Producer
- Refresh behavior
- Persistence requirements
- Reconstructability
- Recovery behavior

A persisted projection does not automatically become
an independent source of truth.

## 5. Transient Processing State

Transient state exists only to support temporary execution.

Examples include:

- Local processing variables
- Temporary computation buffers
- Temporary transformation artifacts
- Atomic-write temporary files

Transient state may be discarded only when doing so
does not violate execution, recovery, audit, or
data-integrity requirements.

## 6. Existing Runtime Boundaries

Inspected components:

backend/server/runtime/persistence/runtime_state_store_integration.py
backend/server/runtime/persistence/runtime_state_history.py
backend/server/orchestration/job_store.py
backend/server/orchestration/queue.py

The runtime persistence integration preserves the
existing authoritative runtime state-store boundary.

The orchestration job store provides persisted job state.

The orchestration queue implementation derives membership
from persisted job status rather than maintaining a
competing in-memory queue list.

Runtime transition history defines immutable evidence records.

No new runtime state store is authorized by this document.

## 7. Job Status and Progress Findings

Inspected directories:

backend/server/data/job_status
backend/server/data/progress

Both directories contained 2,743 JSON files
at the time of inspection.

A sampled job-status record contained execution metadata,
status, attempts, lease information, timestamps,
payload references, and results.

A corresponding progress record contained job identity,
status, percentage, steps, messages, and timestamps.

Both sampled records shared the same job identifier.

The job-status records appear to be durable operational data.

The progress records appear to be operational projections.

Their actual producer ownership, persistence authority,
synchronization behavior, and reconstructability
remain unverified.

These uncertainties must be retained for later
producer-consumer and source-of-truth verification.

## 8. Coordination Boundary

Universal Coordination remains responsible for
its established coordination state and contracts.

UDA does not replace coordination storage,
create a competing coordinator, or redefine
runtime execution semantics.

Specific coordination persistence ownership
requires subsequent verification.

## 9. Persistence Rules

Every persistent dataset must identify:

- Data owner
- Authority
- Schema
- Storage location
- Tenant/workspace scope
- Lifecycle
- Retention
- Integrity requirements
- Recovery requirements
- Producer and consumers

Temporary state must not become durable canonical
data without explicit governance.

Durable state must not be deleted or regenerated
without a verified recovery contract.

## 10. Future Data Stores

All future LinkCraftor stores must follow these
persistence boundaries.

UDA Phase 5.2 will implement automated store
registration, classification, and governance.

New stores must declare whether their contents are
canonical business data, durable operational state,
operational projections, or transient processing state.

Their seven-category UDA classification must also
be registered independently.

## 11. Integration Boundaries

UDA governs data persistence classification.

Universal Runtime governs execution.

Universal Coordination governs coordination.

Platform Security Architecture governs security posture.

PSA 3.1.7 receives appropriate canonical
data asset metadata.

The Owner Control Tower receives governed monitoring
information without becoming another canonical store.

## 12. Certification Requirements

UDA 1.1.4 is complete when:

- Persistence responsibilities are documented.
- Canonical content boundaries are documented.
- Durable operational state is distinguished.
- Operational projections are distinguished.
- Transient state is distinguished.
- Existing Runtime authority is preserved.
- Existing Coordination authority is preserved.
- Unverified ownership questions are recorded.
- Future-store governance is included.
- No existing store or pipeline is modified.
- This document is registered in Git.

## 13. Governing Statement

Persistent data is not synonymous with canonical
business data.

Processing state is not synonymous with temporary data.

Each dataset must be classified according to its
authority, durability, purpose, recovery requirements,
and relationship to existing canonical systems.
