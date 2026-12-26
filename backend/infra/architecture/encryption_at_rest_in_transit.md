# LinkCraftor Encryption at Rest and in Transit Architecture

## Phase

12.1.9 — Encryption at Rest and in Transit

## Status

DESIGN BASELINE — Not deployed

## Encryption at Rest

Approved storage and managed services must use encryption at rest,
including where applicable:

- Amazon S3.
- Amazon EFS.
- Databases.
- Backups.
- Snapshots.
- Container secrets.
- Artifact storage.
- Logs containing approved sensitive data.

AWS-managed or customer-managed KMS keys must follow the approved key
management architecture.

## Encryption in Transit

Internal and external traffic must use encryption where sensitive or
authenticated data is transmitted.

Requirements include:

- HTTPS for public endpoints.
- TLS for edge-to-origin traffic.
- TLS for database connections where supported.
- TLS for service-to-service traffic where required.
- Encrypted secret retrieval.
- Secure queue and event service connections.

## Prohibited Behavior

The implementation must not:

- Transmit secrets over plaintext protocols.
- Store private keys in source code.
- Disable certificate validation without approval.
- Use obsolete TLS protocols.
- Expose private data through public endpoints.
- Treat network isolation as a replacement for encryption.

## Verification

Encryption verification must record:

- Service.
- Resource.
- Encryption status.
- Key identifier.
- TLS policy.
- Certificate.
- Validation date.
- Owner.
- Evidence.

## Terraform Boundary

- No encryption setting is changed.
- No KMS key is created.
- No certificate is created.
- No TLS policy is applied.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No encryption, certificate, key, TLS policy or AWS resource was changed by
this document.