# LinkCraftor Artifact Promotion Architecture

## Phase

9.1.7 — Artifact Promotion Between Environments

## Status

DESIGN BASELINE — Not deployed

## Purpose

Artifact promotion moves a verified artifact through development, testing,
staging and production without rebuilding or silently changing it.

## Promotion Principle

The same verified artifact digest must be promoted between environments.

Promotion must not rebuild the artifact for each environment.

## Promotion Flow

1. Build the artifact.
2. Record source revision and digest.
3. Scan the artifact.
4. Sign the artifact where required.
5. Deploy to DEVELOPMENT.
6. Validate the deployment.
7. Promote the same digest to TESTING.
8. Validate testing.
9. Promote the same digest to STAGING.
10. Approve production promotion separately.

## Promotion Controls

Every promotion must record:

- Artifact name.
- Artifact digest.
- Source revision.
- Origin environment.
- Destination environment.
- Approval identity.
- Validation evidence.
- Timestamp.
- Rollback reference.

## Environment Boundaries

Promotion must not grant an environment access to unrelated secrets,
databases, queues or runtime resources.

Development artifacts must not be promoted automatically to production
without required validation and approval.

## Rollback

Rollback must use a previously verified artifact digest.

Rollback must not require rebuilding an unavailable source revision.

## Terraform Boundary

- No promotion pipeline is created.
- No repository is created.
- No artifact is promoted.
- No deployment is performed.
- No approval workflow is activated.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No artifact, pipeline, promotion record, deployment or AWS resource was
created by this document.