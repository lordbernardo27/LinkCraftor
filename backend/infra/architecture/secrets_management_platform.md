# LinkCraftor Secrets Management Platform Architecture

## Phase

12.1.1 — Secrets Management Platform

## Status

DESIGN BASELINE — Not deployed

## Selected AWS Service

- AWS Secrets Manager
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1

## Purpose

AWS Secrets Manager stores sensitive credentials and secret configuration
used by LinkCraftor services.

Potential secrets include:

- Database credentials.
- External API credentials.
- Webhook secrets.
- OAuth client secrets.
- Internal service credentials.
- Signing secrets.
- Integration credentials.

## Requirements

Secrets must:

- Never be committed to source control.
- Never be embedded in container images.
- Never be placed in frontend assets.
- Be encrypted at rest.
- Use least-privilege access.
- Be environment-specific.
- Be rotated where supported.
- Be audited.
- Be referenced rather than copied into configuration.

## Access

Workloads must retrieve secrets through approved task identities and
authorized secret-access policies.

Secret values must not appear in logs, error messages or telemetry.

## Terraform Boundary

- No secret is created.
- No secret value is stored.
- No secret policy is created.
- No rotation is configured.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No secret, secret version, policy or Secrets Manager resource was created
by this document.