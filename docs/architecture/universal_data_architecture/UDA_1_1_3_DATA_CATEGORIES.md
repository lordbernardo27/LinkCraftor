# UNIVERSAL DATA ARCHITECTURE — DATA CATEGORIES

Document ID: UDA-1.1.3
Architecture: Universal Data Architecture
Phase: 1 — Data Architecture Foundation
Status: ACTIVE
Version: 1.0

## 1. Purpose

Establish the seven governing data categories for LinkCraftor.

Classification must describe the role and authority of each dataset, not merely the directory or file extension in which it resides.

## 2. Canonical Data

Canonical data is the authoritative representation of a defined entity, fact, or data responsibility.

Requirements:
- Explicit canonical owner
- Stable identity
- Governed schema
- Defined tenant/workspace scope where applicable
- Integrity controls
- Lifecycle controls
- Traceable provenance
- Documented recovery requirements

Different canonical datasets may represent different responsibilities without creating competing sources of truth.

Verified architectural examples:
- UUCD: canonical structured document record
- UABS: canonical persisted article body

These classifications describe the inspected design contracts. Production behavior requires separate certification.

## 3. Derived Data

Derived data is generated through computation, extraction, transformation, enrichment, inference, aggregation, or analysis.

Requirements:
- Identify source inputs
- Identify transformation or model version
- Preserve provenance where required
- Define recomputation rules
- Define validity and freshness requirements

Examples requiring dataset-level classification:
- Semantic scores
- Recommendations
- Classifications
- Derived phrase intelligence
- Analytical aggregates

Derived data must not silently replace canonical authority.

## 4. Cached Data

Cached data is retained primarily to improve access speed or reduce repeated computation.

Requirements:
- Identify its authoritative source
- Define cache keys
- Define freshness and expiration
- Define invalidation behavior
- Define tenant/workspace isolation
- Support safe cache reconstruction

A cache must not become an undeclared canonical store.

## 5. Indexed Data

Indexed data is organized for lookup, retrieval, search, ranking, or filtering.

Requirements:
- Identify source datasets
- Define index version
- Define refresh behavior
- Define stale-index detection
- Define reconstruction procedure
- Preserve tenant/workspace isolation

Examples may include:
- Search indexes
- Lookup indexes
- Semantic retrieval indexes
- Phrase retrieval indexes

Index classification does not automatically apply to every stored phrase, vector, or semantic artifact.

## 6. Replicated Data

Replicated data is an authorized copy maintained for availability, performance, recovery, or geographic distribution.

Requirements:
- Identify the authoritative source
- Define replication direction
- Define consistency requirements
- Define synchronization behavior
- Define failover behavior
- Define access and isolation controls

A replica must not independently become canonical without an approved authority transition.

## 7. Temporary Data

Temporary data supports intermediate processing, validation, handoff, computation, or execution.

Requirements:
- Define generating component
- Define processing purpose
- Define lifetime
- Define cleanup behavior
- Define failure and retry behavior
- Prevent unauthorized promotion to canonical storage

Examples may include:
- Temporary write files
- Intermediate handoff payloads
- Processing scratch data

Runtime jobs, ledgers, checkpoints, and audit evidence must not automatically be classified as temporary merely because they support processing.

## 8. Archived Data

Archived data is retained outside normal active operational use for historical, governance, legal, recovery, or audit purposes.

Requirements:
- Identify original source
- Define retention purpose
- Define retention duration
- Define restoration requirements
- Define integrity controls
- Define access restrictions
- Define eventual deletion requirements

Archives and backups are not automatically interchangeable.

Backup copies may also carry a replicated or recovery-related role.

## 9. Classification Rules

1. Classify datasets according to their actual role.
2. Do not classify solely by directory name or extension.
3. Distinguish canonical authority from storage format.
4. Distinguish source artifacts from derived representations.
5. Distinguish operational state from temporary processing data.
6. Distinguish archives from recovery backups.
7. Preserve separately governed canonical responsibilities.
8. Record supporting implementation evidence.
9. Mark unverified classifications explicitly.
10. Never alter or delete existing data solely to satisfy classification.

## 10. Confirmed LinkCraftor Architecture Evidence

### UUCD

Evidence:
backend/server/universal_unified_content_document/uucd_engine_v1.py

The inspected engine defines a structured UUCD Record without content_body and generates a body reference.

The engine reports NOT_PERSISTED before downstream persistence.

### UABS

Evidence:
backend/server/universal_article_body_store/body_store_repository_v1.py
backend/server/universal_article_body_store/body_store_writer_v1.py

The repository exposes canonical body storage, reading, verification, metadata, and workspace listing operations.

The writer validates handoff envelopes, workspace boundaries, content hashes, and atomic persistence.

### Relationship

UUCD and UABS represent separate canonical responsibilities:
- UUCD owns the structured document representation.
- UABS owns the exact persisted article body.

Their operational end-to-end integration remains subject to separate verification.

## 11. Existing Store Classification Register

The following stores were discovered and require dataset-level ownership and authority verification:

- raw_website_html
- runtime_backups
- orchestration_archive
- dis
- phrase_pools
- udare_store
- universal_unified_content_documents
- universal_article_body_store
- jobs
- queues
- progress
- job_status
- semantic
- semantic_memory
- semantic_reasoning
- entity_graph_v2
- target_pools
- reports
- certification_reports

Additional stores discovered under backend/server/data remain in scope.

No unverified store is automatically assigned canonical authority.

## 12. Security Integration

UDA classifications supply data-role and canonical metadata to the wider governance architecture.

Sensitivity and security posture remain separately governed.

PSA 3.1.7 — Security Data Asset Inventory associates governed data assets with SEC-DATA identifiers, security status, exposure, sensitivity, ownership, criticality, and evidence.

UDA data categories must not replace PSA security classifications.

## 13. Certification Requirements

UDA 1.1.3 is complete when:

- all seven data categories are defined
- category boundaries are documented
- canonical and derived responsibilities are distinguished
- temporary and persistent responsibilities are distinguished
- archive and replication purposes are distinguished
- existing verified evidence is recorded
- unresolved store classifications are explicitly retained for subsequent verification
- no existing pipeline or store is modified
- the document is version controlled

## 14. Governing Statement

Every LinkCraftor dataset must have a documented data-role classification supported by implementation evidence.

Canonical authority must remain explicit.

Classification must not introduce duplicate stores, alter existing runtime behavior, or silently change data ownership.
## 15. Future Data Store Governance

The seven UDA data categories apply to all existing and future LinkCraftor data stores.

New stores must be governed through the Automated Data Store Registration and Classification System defined under UDA Phase 5.2.

Requirements:

- Automatically discover newly introduced data stores.
- Register stores through approved creation or deployment workflows.
- Assign stable UDA store identifiers.
- Require explicit producer and canonical ownership declarations.
- Register schemas, versions, and storage locations.
- Validate tenant and workspace boundaries.
- Register lifecycle, retention, lineage, and access requirements.
- Validate classifications against the seven governing data categories.
- Detect unknown, unregistered, and unauthorized stores.
- Flag missing or conflicting classifications for review.
- Prevent unauthorized promotion of derived or temporary data into canonical authority.
- Synchronize appropriate asset metadata with PSA 3.1.7.
- Expose registration status and violations to the Owner Control Tower.
- Preserve independence between UDA registration and Universal Runtime registration.

Classification must not be inferred solely from directory names or file extensions.

Existing stores must be discovered and reconciled against the UDA registry.

Future stores must be registered automatically through approved integration mechanisms.

The full automation implementation and certification belong to UDA Phase 5.2.

