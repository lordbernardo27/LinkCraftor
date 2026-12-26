# LinkCraftor Application Artifact Registry Architecture

## Phase

9.1.2 — Application Artifact Registry

## Status

DESIGN BASELINE — Not deployed

## Selected AWS Services

- Container artifacts: Amazon ECR
- Non-container artifacts: Private Amazon S3
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1

## Purpose

The application artifact registry stores approved deployment artifacts that
are not container images.

Potential artifacts include:

- Frontend build packages.
- Deployment manifests.
- Infrastructure bundles.
- Runtime configuration templates without secrets.
- Migration packages.
- Documentation packages.
- Verification reports.
- Checksums and provenance records.

## Storage Requirements

Application artifacts must:

- Remain private.
- Use environment-specific storage.
- Use encryption at rest.
- Use versioning.
- Use least-privilege access.
- Record artifact ownership.
- Record creation and promotion evidence.
- Support controlled rollback.
- Prevent public access.

## Secret Boundary

Artifacts must not contain:

- AWS access keys.
- Database passwords.
- Signing private keys.
- Session secrets.
- Customer private data.
- Unapproved tenant information.
- Production secrets in development artifacts.

Secrets must be retrieved through the approved secrets architecture.

## Repository Separation

Development artifacts must remain separate from:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.

## Terraform Boundary

- No S3 artifact bucket is created.
- No bucket policy is created.
- No ECR repository is created.
- No artifact is uploaded.
- No lifecycle rule is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No application artifact bucket, registry, policy, object or repository was
created by this document.