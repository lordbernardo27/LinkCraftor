# LinkCraftor Operating System and Platform Patching Architecture

## Phase

18.1.5 — Operating System and Platform Patching

## Status

DESIGN BASELINE — Not deployed

## Selected AWS Service

- AWS Systems Manager where patchable resources are approved.
- Managed Fargate platform updates where applicable.

## Purpose

Patching reduces exposure to operating-system, runtime, container-platform
and managed-service vulnerabilities.

## Scope

Patching must address:

- Operating systems where used.
- Container base images.
- ECS platform versions.
- Build environments.
- Runtime dependencies.
- Managed service versions.
- Security libraries.

## Requirements

Patching must include:

- Asset identification.
- Vulnerability assessment.
- Priority.
- Test environment validation.
- Deployment window.
- Rollback.
- Verification.
- Evidence.

## Environment Order

Patching must progress through:

1. DEVELOPMENT.
2. TESTING.
3. STAGING.
4. PRODUCTION.

Emergency security patches may use an approved expedited process.

## Terraform Boundary

- No patch baseline is created.
- No patch operation is executed.
- No image is rebuilt.
- No service is modified.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No patch baseline, patch operation, image, service or AWS resource was
created by this document.