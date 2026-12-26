# LinkCraftor Storage Lifecycle Policies

## Phase

10.1.8 — Storage Lifecycle Policies

## Status

DESIGN BASELINE — Not deployed

## Purpose

Lifecycle policies control storage transition, retention and deletion
without removing data that is still required for operation, recovery or
audit.

## Lifecycle Classes

Storage must be classified as:

- Active.
- Temporary.
- Infrequent access.
- Archive.
- Backup.
- Snapshot.
- Legal or incident hold.

## Lifecycle Controls

Policies must define:

- Transition timing.
- Expiration timing.
- Version retention.
- Noncurrent-version handling.
- Incomplete-upload cleanup.
- Temporary-object cleanup.
- Archive transition.
- Backup retention.
- Exception handling.

## Safety

Lifecycle policies must not delete:

- Current production data.
- Active job inputs.
- Required rollback artifacts.
- Recovery evidence.
- Incident-held data.
- Data subject to approved retention requirements.

## Auditability

Lifecycle actions must be:

- Reviewable.
- Environment-specific.
- Owner-controlled.
- Logged where supported.
- Tested before production enforcement.

## Terraform Boundary

- No lifecycle policy is created.
- No object is transitioned.
- No object is deleted.
- No snapshot is expired.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No lifecycle rule, transition, expiration or storage resource was created
by this document.