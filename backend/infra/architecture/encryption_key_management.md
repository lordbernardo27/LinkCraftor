# LinkCraftor Encryption Key Management Architecture

## Phase

12.1.5 — Encryption Key Management

## Selected AWS Service

- AWS Key Management Service
- Environment: DEVELOPMENT
- Primary region: eu-west-1

## Status

DESIGN BASELINE — Not deployed

## Purpose

AWS KMS provides controlled encryption-key management for LinkCraftor
data, secrets, storage, backups and approved service integrations.

## Key Separation

Keys must be separated by:

- Environment.
- Data classification.
- Service ownership.
- Region.
- Lifecycle.
- Compliance requirement.

Development keys must not encrypt production data.

## Key Controls

Every customer-managed key must have:

- An owner.
- A purpose.
- Key administrators.
- Key users.
- Rotation settings.
- Alias and tagging.
- Usage monitoring.
- Deletion protection.
- Recovery procedures.

## Access

Key usage must be limited to authorized AWS services and workload
identities.

Key administration must be separate from ordinary application access.

## Terraform Boundary

- No KMS key is created.
- No alias is created.
- No key policy is created.
- No grant is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No KMS key, alias, policy, grant or cryptographic resource was created by
this document.