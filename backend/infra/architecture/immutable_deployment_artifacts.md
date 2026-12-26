# LinkCraftor Immutable Deployment Artifact Architecture

## Phase

9.1.4 — Immutable Deployment Artifacts

## Status

DESIGN BASELINE — Not deployed

## Purpose

Immutable artifacts ensure that an approved deployment cannot silently
change after validation.

## Immutability Requirements

Deployable artifacts must:

- Be stored under immutable identifiers.
- Be addressed by content digest.
- Not be overwritten after approval.
- Preserve source and build metadata.
- Preserve security-scan results.
- Preserve signing evidence.
- Support exact rollback.
- Remain available for the required retention period.

## Container Images

Container repositories must use immutable image tags where supported.

Deployment configuration must use image digests rather than floating tags.

An approved image must not be replaced with different content under the
same deployment identity.

## Application Packages

Application packages must use:

- Versioned paths.
- Object versioning.
- Checksums.
- Access restrictions.
- Promotion records.
- Release metadata.

## Change Handling

A changed artifact requires:

1. A new version.
2. A new checksum.
3. A new scan.
4. A new approval.
5. A new promotion record.
6. A new deployment reference.

## Terraform Boundary

- No repository is created.
- No immutable tag policy is applied.
- No artifact is uploaded.
- No image is pushed.
- No deployment is performed.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No immutable artifact, registry policy, image or application package was
created by this document.