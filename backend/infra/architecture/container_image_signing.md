# LinkCraftor Container Image Signing Architecture

## Phase

9.1.5 — Container Image Signing

## Status

DESIGN BASELINE — Not deployed

## Selected AWS Service

- Provider: AWS
- Signing service: AWS Signer where approved
- Image registry: Amazon ECR
- Environment: DEVELOPMENT
- Primary region: eu-west-1

## Purpose

Container image signing provides evidence that a deployed image was produced
by an approved build and was not modified after signing.

## Signing Requirements

Images must be signed only after:

- Successful build validation.
- Vulnerability scanning.
- Artifact integrity verification.
- Source and build provenance recording.
- Environment approval.

## Verification

Before deployment, the platform must verify:

- Image digest.
- Signature presence.
- Signing identity.
- Signing profile.
- Signature validity.
- Artifact provenance.
- Environment approval.
- Scan status.

Unsigned or invalid images must not be deployed.

## Key Security

Signing keys and signing profiles must:

- Remain managed by approved AWS services.
- Use restricted access.
- Be auditable.
- Support rotation.
- Never be committed to source code.
- Never be embedded in containers.
- Never be exposed to application workloads.

## Environment Separation

Development signing identities and profiles must remain separate from:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.

## Terraform Boundary

- No signing profile is created.
- No signing key is created.
- No image is signed.
- No verification policy is applied.
- No ECR repository is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No signing profile, image signature, key configuration or verification
resource was created by this document.