# LinkCraftor Metadata Database Infrastructure

## Phase

11.1.3 — Metadata Database Infrastructure

## Status

DESIGN BASELINE — Not deployed

## Purpose

The metadata database stores structured references and operational metadata
used by LinkCraftor services.

Potential metadata includes:

- Document metadata.
- Website and page metadata.
- Source fingerprints.
- Processing status.
- Canonical identifiers.
- Workspace relationships.
- Artifact references.
- Search and indexing metadata.
- Certification evidence references.

## Selected Database Model

The baseline relational metadata store uses Amazon Aurora PostgreSQL-
Compatible where transactional consistency and relational queries are
required.

High-volume key-value workloads may use a separate approved managed data
service after workload evidence is available.

## Security

Metadata access must enforce:

- Tenant isolation.
- Workspace authorization.
- Service-specific database roles.
- Encryption.
- Private network access.
- Auditability.
- No public database access.

## Performance

The design must evaluate:

- Indexing.
- Query patterns.
- Partitioning.
- Read scaling.
- Connection pooling.
- Retention.
- Hot-key behavior.
- Metadata growth.

## Terraform Boundary

- No database cluster is created.
- No table is created.
- No index is created.
- No database role is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No metadata database, schema, table, role or other resource was created by
this document.