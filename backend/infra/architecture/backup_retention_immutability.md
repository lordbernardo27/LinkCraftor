# LinkCraftor Backup Retention and Immutability Architecture

## Phase

16.1.5 — Backup Retention and Immutability

## Status

DESIGN BASELINE — Not deployed

## Purpose

Retention and immutability protect backups from accidental deletion,
malicious alteration and premature expiration.

## Retention Classes

Backups must be classified as:

- Operational recovery.
- Short-term rollback.
- Long-term recovery.
- Security investigation.
- Disaster recovery.
- Legal or incident hold.

## Immutability

Required controls may include:

- Protected recovery points.
- Restricted deletion.
- Separate backup access.
- Retention locks where appropriate.
- Encryption.
- Administrative separation.
- Audit logging.

## Deletion

Backups must not be deleted while:

- Required by an active retention period.
- Under investigation.
- Needed for a recovery plan.
- Required by a legal or operational hold.
- Needed for rollback.

## Environment Isolation

Development backups must remain separate from production backups and
must not contain production data without explicit approval.

## Terraform Boundary

- No retention policy is created.
- No immutable backup is created.
- No recovery point is locked.
- No backup is deleted.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No retention rule, immutable backup, recovery point or AWS resource was
created by this document.