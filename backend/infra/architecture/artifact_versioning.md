# LinkCraftor Artifact Versioning Architecture

## Phase

9.1.3 — Artifact Versioning

## Status

DESIGN BASELINE — Not deployed

## Purpose

Artifact versioning ensures that every deployable container image and
application package can be uniquely identified, verified and reproduced.

## Version Identity

Every artifact must have:

- Artifact name.
- Environment.
- Application or service name.
- Source revision.
- Build identifier.
- Creation timestamp.
- Content digest.
- Release version.
- Owning team or service.
- Dependency metadata where applicable.

## Container Versioning

Container images must be identified by immutable digests.

Tags may provide human-readable references, but deployment systems must
resolve the final image by digest.

Mutable tags must not be used as the final production deployment identity.

## Application Artifact Versioning

Non-container artifacts must use:

- Versioned object paths.
- Immutable object versions.
- Checksums.
- Build metadata.
- Source revision references.
- Environment ownership.

## Version Rules

Version identifiers must:

- Be deterministic.
- Be unique.
- Be traceable to source.
- Avoid silent overwriting.
- Support rollback.
- Remain readable by operators.
- Be recorded in deployment evidence.

## Terraform Boundary

- No artifact is created.
- No image is pushed.
- No versioning policy is applied.
- No repository is created.
- No S3 object is uploaded.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No artifact, image, version, repository or storage resource was created by
this document.