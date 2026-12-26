# LinkCraftor Universal Runtime Storage Architecture

## Phase

10.1.3 — Universal Runtime Storage

## Status

DESIGN BASELINE — Not deployed

## Purpose

Universal runtime storage provides durable and temporary storage for
LinkCraftor's runtime execution services.

## Storage Model

The universal runtime must use the correct storage type for each need:

- Amazon S3 for durable objects and processing results.
- Amazon EFS only for approved shared filesystem requirements.
- Ephemeral container storage for disposable intermediate data.
- Databases for authoritative structured state.

## Runtime Requirements

Runtime storage must support:

- Workspace and tenant separation.
- Object provenance.
- Versioning where required.
- Checksum validation.
- Access authorization.
- Processing-state recovery.
- Retention controls.
- Failure and retry handling.

## Security

Runtime services must access storage through:

- Dedicated task roles.
- Least-privilege policies.
- Private endpoints.
- Explicit bucket or filesystem permissions.
- Tenant and workspace authorization.

## Isolation

Runtime storage must remain separate from:

- Development, testing, staging and production.
- Unrelated tenants.
- Worker-only temporary storage.
- Administrative storage.
- Backup and archive storage.

## Terraform Boundary

- No S3 bucket is created.
- No EFS file system is created.
- No object is uploaded.
- No runtime storage policy is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No universal runtime storage resource or data was created by this
document.