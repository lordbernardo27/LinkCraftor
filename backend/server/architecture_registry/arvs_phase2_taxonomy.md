# ARVS Phase 2 — Architecture Taxonomy

Status: Working design; not yet validated or frozen.

## 2.1 Registration levels

The existing Central Architecture Registry currently supports two persisted levels:

1. Architecture record — identified by architecture_id. It has an architecture name, family, version, status, canonical root, owner, and a components list. This is the current independently registered and versioned level.
2. Component within an architecture — identified by component_id within its parent architecture. The Registry currently requires its name and canonical_path. It is nested under the architecture and does not currently have an independent version, owner approval, or activation lifecycle.

A component ID is interpreted together with its parent architecture ID; it is not assumed to be globally unique. A component's inclusion does not itself register an executable job with URRS or Universal Runtime.

System, subsystem, service, engine, pipeline, and stage are classification concepts to define in 2.2. They are not claimed to be separate persisted registration levels today. Any future independent registration level or component-level versioning requires an explicit schema and service change, migration assessment, and verification; this taxonomy document does not silently introduce one.

ARVS will use its own architecture record in the existing Registry when registration is implemented in Phase 8. Its charter and other non-executable design documents may be linked as components. No ARVS Registry record is claimed to exist yet.
## 2.2 Architecture item classes

These classes describe an item's role; they do not create additional persisted registration levels in the current Registry.

- System: a substantial governed capability with its own purpose and boundary. It may warrant an architecture record when it needs independent ownership, versioning, and lifecycle decisions.
- Subsystem: a bounded capability within a system. It may be a component of its parent or an architecture record if independently governed.
- Service: a callable capability with a defined interface and operational responsibility.
- Engine: a component that applies specialized processing or decision logic.
- Pipeline: an ordered workflow that connects processing steps and handoffs.
- Stage: a distinct step within a pipeline with a defined input, output, or handoff.

Classification and registration level are separate decisions. A service, engine, or pipeline is not automatically a separate architecture record; a stage is not automatically an independently versioned architecture. Register an item at the architecture-record level only when independent governance is justified. Otherwise, represent it under the appropriate parent architecture, subject to the Registry's component rules.

An item may participate in more than one relationship, but it must have a clearly identified governing architecture. Classifying a pipeline or stage here does not register an executable job with URRS, connect it to Universal Runtime, or certify its execution.

The current Registry has no dedicated field for these item classes. This section defines the taxonomy for later schema and registration-rule work; it does not claim that class values are already stored or enforced.