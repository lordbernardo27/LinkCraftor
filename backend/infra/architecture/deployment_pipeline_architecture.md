# LinkCraftor Deployment Pipeline Architecture

## Phase

14.1.3 — Deployment Pipeline Architecture

## Status

DESIGN BASELINE — Not deployed

## Purpose

The deployment pipeline coordinates source validation, artifact creation,
environment promotion, deployment and release evidence.

## Pipeline Stages

The pipeline must support:

- Source retrieval.
- Continuous integration.
- Artifact creation.
- Artifact signing and scanning.
- Development deployment.
- Development verification.
- Testing promotion.
- Staging promotion.
- Production approval.
- Production deployment.
- Post-deployment validation.
- Rollback.

## Artifact Rule

The pipeline must promote the same verified artifact digest between
environments.

Each environment must not rebuild an otherwise identical release artifact.

## Pipeline Security

Pipeline actions must use:

- Dedicated IAM identities.
- Least privilege.
- Environment-specific permissions.
- Restricted manual approvals.
- Immutable artifacts.
- Auditable stage transitions.
- Protected production actions.

## Failure Behavior

A failed stage must:

- Stop downstream deployment.
- Preserve logs and evidence.
- Identify the failed artifact.
- Prevent partial promotion.
- Provide a controlled retry or rollback path.

## Terraform Boundary

- No pipeline is created.
- No stage is activated.
- No approval action is configured.
- No deployment is performed.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No deployment pipeline, stage, approval action or AWS resource was created
by this document.