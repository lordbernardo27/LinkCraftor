# UDA 1.1.6 — CANONICAL SOURCE-OF-TRUTH RULES

Document ID: UDA-1.1.6
Architecture: Universal Data Architecture
Phase: 1 — Data Architecture Foundation
Version: 1.0
Status: ACTIVE — POLICY BASELINE

## 1. Purpose

Define how LinkCraftor establishes, records, protects,
and resolves canonical sources of truth across
its data stores, pipelines, and infrastructure.

UDA governs data authority metadata without
automatically assuming ownership of underlying
business, content, runtime, or security records.

## 2. Governing Principle

Every governed logical dataset must have one
declared authoritative source within its scope.

Multiple replicas, caches, indexes, projections,
and processing copies may exist.

Those copies must not independently redefine
the authoritative information they represent.

Authority may be partitioned by data domain,
field, workspace, version, or lifecycle where
those boundaries are explicitly documented.

## 3. Canonical Authority Contract

Each governed dataset must identify:

1. Stable data asset identity
2. Logical dataset name
3. Authoritative subsystem
4. Authoritative store or repository
5. Authoritative fields and scope
6. Workspace or tenant boundary
7. Producer and authorized writers
8. Consumers and read models
9. Schema and version
10. Integrity and provenance requirements
11. Replication and synchronization rules
12. Recovery and restoration authority
13. Retention and lifecycle requirements
14. Security classification
15. Evidence supporting the authority declaration

Unverified ownership must not be represented
as certified canonical authority.

## 4. Existing Content Authorities

Known architectural responsibilities include:

UABS:
Authoritative persisted article-body content.

UUCD:
Structured document record contract and
corresponding governed record responsibility.

Actual end-to-end UUCD persistence ownership
remains subject to verification.

Content representations must not compete
with their approved authoritative stores.

## 5. Runtime and Orchestration Authorities

Universal Runtime retains authority over
its established execution-state domains.

The existing Runtime State Store Integration
preserves the authoritative runtime-store boundary.

The orchestration job store persists
orchestration job records.

The orchestration queue implementation derives
queue membership from persisted job status.

Runtime history carries immutable
transition-evidence contracts.

UDA must not create substitute runtime stores,
job registries, coordinators, or worker systems.

## 6. Semantic Intelligence Authority

Semantic profiles are governed as semantic
artifacts rather than replacement article bodies.

The semantic article profile store declares
source_authority as required profile information.

Semantic derived data must preserve lineage
to its approved upstream content authority.

Actual store-level authority and lifecycle
remain subject to subsequent verification.

## 7. Distinct Pipeline Authorities

Website Knowledge and Linking Target pipelines
have different data purposes.

Website Knowledge uses independently governed
acquisition inventory and content-processing
responsibilities.

Linking Target Pipeline:

Connect Domain -> Site Sources -> URL Cleaner ->
Site Pages -> Live Domain Target Pool ->
Active Target Set

The Linking Target Pipeline's Site Pages store
does not become the Website Knowledge Pipeline's
acquisition URL authority.

Shared discovery evidence does not automatically
make downstream inventories interchangeable.

## 8. Replicas, Projections, and Caches

A replica reproduces approved authoritative data.

A projection presents an authorized view
or transformation of upstream records.

A cache accelerates access without becoming
the source of truth.

An index supports retrieval and must retain
traceable linkage to its source records.

Each must declare:

- Upstream authority
- Derivation or synchronization method
- Refresh and invalidation behavior
- Reconstructability
- Conflict and recovery handling

Independent persistent copies do not acquire
authority merely because they exist.

## 9. Conflicting Authority Claims

When two stores appear to claim authority
over the same logical information:

- Record both claims.
- Identify the affected data scope.
- Inspect producer and consumer relationships.
- Check schema and provenance evidence.
- Determine whether responsibilities differ.
- Preserve existing data and execution behavior.
- Record the conflict as unresolved if necessary.
- Escalate through approved architecture governance.

No automatic overwrite, deletion, migration,
or authority transfer is permitted.

## 10. UDA Authority Metadata

UDA is responsible for governing:

- Data asset identities
- Dataset classifications
- Declared source-of-truth relationships
- Data ownership metadata
- Store governance and lifecycle metadata
- Producer-consumer relationships
- Data authority verification evidence

UDA authority over this metadata does not
transfer business-data ownership away
from existing authoritative subsystems.

UDA Phase 5.2 will govern automated
registration and classification of
existing and future data stores.

## 11. Security Inventory Integration

The existing implementation:

backend/server/architecture_registry/
security_data_asset_inventory_bridge.py

requires source and source_authority
for registered security data assets.

Its UDA projection explicitly assigns:

source = universal-data-architecture
source_authority = universal-data-architecture

This identifies the provenance and authority
of the UDA-originated asset metadata projection.

It does not grant UDA ownership of underlying
runtime, content, or other domain records.

The bridge also supports looking up existing
security assets by asset_key and preserving
the existing security_data_asset_id during
the inspected replacement pathway.

Full field ownership, collision handling,
and synchronization behavior require
subsequent integration verification.

UDA must reuse the existing approved
security inventory bridge.

A competing security asset inventory
must not be introduced.

## 12. Owner Control Tower Boundary

The Owner Control Tower may consume governed
data authority and security inventory projections.

It must not become a competing authoritative
content, job, or runtime-state store.

Owner oversight must respect existing
security and access-control boundaries.

## 13. Source-of-Truth Changes

Changing canonical ownership requires:

- Verified existing authority
- Documented reason for change
- Producer-consumer dependency analysis
- Workspace and tenant impact assessment
- Integrity and lineage preservation
- Security review
- Migration and recovery planning
- Explicit architectural approval
- Regression and end-to-end verification
- Updated UDA authority metadata

Documentation alone does not authorize
a change to production ownership.

## 14. Outstanding Verification

The following remain unresolved:

- Complete store-by-store authority inventory
- Actual UUCD record persistence ownership
- Job-status and progress-store ownership
- Coordination persistence authority
- Complete semantic profile store ownership
- Security bridge field-level merge rules
- Platform-wide canonical conflict detection
- Full producer-consumer authority mapping

These must be tracked during subsequent
UDA implementation and certification work.

## 15. Certification Requirements

UDA 1.1.6 policy-baseline certification requires:

- Canonical authority principle documented
- Authority declaration contract defined
- Existing content authorities recognized
- Runtime and Orchestration authority preserved
- Semantic responsibilities distinguished
- Website Knowledge and Linking Target separated
- Replicas, projections, caches, and indexes governed
- Conflict-resolution rules documented
- UDA metadata authority distinguished
- Existing Security Inventory bridge reused
- Owner Control Tower boundary defined
- Unverified authority claims recorded
- No existing store or pipeline modified
- Governing document verified and staged in Git

Policy-baseline certification does not mean
all individual store authorities have
already received technical certification.

## 16. Governing Statement

One authoritative source must govern each
defined logical dataset and ownership scope.

UDA records and governs that authority.

UDA does not replace the existing systems
that legitimately own and maintain the data.

Authority must be established from verified
contracts, storage behavior, lineage,
and producer-consumer evidence.
