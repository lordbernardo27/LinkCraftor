# UDA 1.1.5 — UNNECESSARY INTERMEDIATE PERSISTENT STORES

Document ID: UDA-1.1.5
Architecture: Universal Data Architecture
Phase: 1 — Data Architecture Foundation
Version: 1.0
Status: ACTIVE — POLICY BASELINE

## 1. Purpose

Prevent unnecessary persistent copies of information
between LinkCraftor pipeline stages while preserving
legitimate storage, recovery, security, and audit needs.

This document establishes governance requirements.
It does not certify that all existing stores have
already been inventoried or optimized.

## 2. Governing Principle

Pipeline stage boundaries do not automatically
require separate persistent stores.

A persistent intermediate store must have a
documented and independently justified purpose.

Existing stores must not be deleted or bypassed
solely because they contain intermediate data.

## 3. Authorized Reasons for Persistence

Intermediate persistence may be justified by:

- Canonical data ownership
- Durable execution or recovery checkpoints
- Replay and retry requirements
- Independently governed pipeline handoffs
- Integrity and provenance evidence
- Audit and regulatory retention requirements
- Performance needs supported by evidence
- Security isolation or access-control boundaries
- Approved versioning or historical preservation

Every justification must identify its data authority,
producer, consumers, lifecycle, and retention needs.

## 4. Potentially Unnecessary Persistence

The following require investigation:

- Multiple permanent copies of identical data
  without distinct authorized purposes
- Temporary transformation outputs retained
  indefinitely without justification
- Redundant stage-level stores whose contents
  can be safely reconstructed
- Persistent projections without documented
  recovery or refresh requirements
- Abandoned stores with no verified consumers
- Legacy stores superseded by canonical systems
- Storage created solely because a pipeline
  passes through another processing stage

These are review triggers, not automatic defects.

## 5. Existing Architecture Findings

Inspected code provides evidence of local controls:

- UABS body_store_writer_v1.py identifies a
  canonical article-body storage root.

- WUC certified_wuc_input.py declares that
  WUC does not persist article bodies or copy
  them into an intermediate store.

- Runtime idempotency_duplicate_control.py
  reports no duplicate store in an inspected
  certification result.

- Uploaded-file rollback code validates
  canonical document identity and registry
  filename consistency.

- The orchestration job store includes a
  UDARE-specific unauthorized status guard.

These findings do not establish complete
platform-wide redundant-store prevention.

## 6. Existing Pipeline Preservation

This policy applies to both major pathways:

Website Knowledge Pipeline:
Connected Domain -> Site Sources -> Acquisition ->
Raw HTML -> Cleaner -> Clean HTML ->
Article Extraction -> Normalization ->
WUC -> UUCD -> UABS -> Certification

Linking Target Pipeline:
Connect Domain -> Site Sources -> URL Cleaner ->
Site Pages -> Live Domain Target Pool ->
Active Target Set

The pathways have distinct data purposes.

The Linking Target Pipeline's Site Pages store
must not be conflated with the Website Knowledge
Pipeline's acquisition URL inventory.

This document does not authorize pipeline
rewiring, deletion, or consolidation.

## 7. Intermediate Store Review Contract

Each intermediate persistent store must be reviewed for:

1. Store identity and location
2. Data category and persistence responsibility
3. Producer and consumers
4. Canonical source of truth
5. Distinct reason for persistence
6. Recovery and replay requirements
7. Reconstructability
8. Retention requirements
9. Workspace and tenant boundaries
10. Integrity and provenance
11. Security and access requirements
12. Existing dependencies
13. Migration risk
14. Proposed disposition
15. Supporting verification evidence

## 8. Permitted Dispositions

A reviewed store may be classified as:

RETAIN:
A justified persistent store with an approved purpose.

OPTIMIZE:
A justified store requiring lifecycle, retention,
or duplication improvements.

CONSOLIDATE_CANDIDATE:
A possible duplicate requiring dependency,
authority, and recovery verification.

TRANSIENT_CANDIDATE:
Information potentially suitable for
nonpersistent execution handling.

DECOMMISSION_CANDIDATE:
A potentially unnecessary store requiring
formal migration and removal approval.

UNVERIFIED:
Insufficient evidence to determine disposition.

No candidate classification authorizes deletion.

## 9. Mandatory Removal Safeguards

Before decommissioning any persistent store:

- Confirm authoritative data ownership.
- Identify all producers and consumers.
- Verify dependency and workspace impact.
- Verify recovery and replay requirements.
- Preserve required audit and integrity evidence.
- Design a migration or reconstruction plan.
- Test the affected pipeline.
- Obtain architectural authorization.
- Establish rollback procedures.
- Verify post-change behavior.

No existing persistent store may be removed
under Phase 1 documentation work.

## 10. Automation and Future Stores

UDA Phase 5.2 will govern automated data-store
registration and classification.

New persistent stores must register their
purpose, ownership, classification, dependencies,
and retention justification.

Future automated detection may flag potential
redundancy for review.

Automated discovery must not independently
delete or merge stores.

## 11. Integration Boundaries

UDA owns data-store classification and
persistence governance.

Universal Runtime retains execution and
runtime-state authority.

Universal Coordination retains coordination
responsibilities.

Platform Security Architecture receives
relevant data asset metadata through
the approved PSA 3.1.7 integration.

The Owner Control Tower may display
store-governance findings without becoming
another authoritative content store.

## 12. Outstanding Verification

The following remain unverified:

- Complete intermediate-store inventory
- Platform-wide producer-consumer mapping
- Store-by-store reconstructability
- Redundant persistence across all pipelines
- Existing legacy-store dependency status
- Storage cost and retention optimization
- Actual automated prevention coverage

These findings must be tracked during
subsequent UDA inventory, classification,
lineage, optimization, and certification phases.

## 13. Certification Requirements

UDA 1.1.5 policy-baseline certification requires:

- Persistence justification rules documented
- Legitimate intermediate stores protected
- Potential redundancy criteria documented
- Review contract documented
- Disposition categories documented
- Removal safeguards documented
- Both pipeline boundaries preserved
- Existing local safeguards recorded
- Outstanding verification explicitly tracked
- Phase 5.2 automation linkage recorded
- No production store modified
- Governing document staged in Git

Policy-baseline certification does not constitute
store-by-store elimination certification.

## 14. Governing Statement

Do not persist data merely because a pipeline
contains another processing stage.

Do not eliminate persistent data merely because
it is intermediate.

Persistence must be governed by authority,
purpose, durability, recovery, integrity,
security, and lifecycle requirements.
