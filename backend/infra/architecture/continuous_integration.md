# LinkCraftor Continuous Integration Architecture

## Phase

14.1.1 — Continuous Integration

## Status

DESIGN BASELINE — Not deployed

## Selected AWS Services

- AWS CodePipeline.
- AWS CodeBuild.
- Amazon ECR.
- Private Amazon S3 artifact storage.
- Environment: DEVELOPMENT.
- Primary region: eu-west-1.

## Purpose

Continuous integration validates LinkCraftor source changes and produces
approved, traceable build artifacts.

## CI Responsibilities

The CI process must:

- Retrieve source from the approved repository.
- Validate source structure.
- Run unit tests.
- Run integration tests where required.
- Run static analysis.
- Build frontend assets.
- Build container images.
- Generate checksums.
- Produce provenance metadata.
- Run security checks.
- Publish only approved artifacts.

## Security

CI must not expose:

- Long-term AWS credentials.
- Production secrets.
- Customer data.
- Private signing keys.
- Unapproved environment configuration.

CI identities must use least privilege.

## Quality Gate

A build must fail when:

- Required tests fail.
- Security checks fail.
- Artifact generation fails.
- Checksums cannot be generated.
- Required metadata is missing.
- The source revision is not traceable.

## Terraform Boundary

- No pipeline is created.
- No CodeBuild project is created.
- No build is executed.
- No artifact is published.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No CI pipeline, build project, build artifact or AWS resource was created
by this document.