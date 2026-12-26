# LinkCraftor Continuous Deployment Architecture

## Phase

14.1.2 — Continuous Deployment

## Status

DESIGN BASELINE — Not deployed

## Selected AWS Services

- AWS CodePipeline.
- AWS CodeDeploy for ECS deployments where approved.
- Amazon ECS on AWS Fargate.
- Amazon ECR.
- Environment: DEVELOPMENT.
- Primary region: eu-west-1.

## Purpose

Continuous deployment promotes verified artifacts through approved
environments using controlled deployment strategies.

## Deployment Principles

Continuous deployment must:

- Deploy immutable artifacts.
- Use environment-specific permissions.
- Require successful validation.
- Preserve rollback capability.
- Prevent direct production deployment without approval.
- Record deployment evidence.
- Stop on failed health checks.

## Environment Flow

The intended flow is:

1. Build in the CI environment.
2. Validate and scan the artifact.
3. Deploy to DEVELOPMENT.
4. Validate the development deployment.
5. Promote to TESTING.
6. Promote to STAGING after approval.
7. Promote to PRODUCTION through an approved release gate.

## Security

Deployment identities must not have unnecessary access to:

- Secrets.
- Databases.
- Unrelated environments.
- Unrelated ECS services.
- Artifact repositories.
- Administrative functions.

## Terraform Boundary

- No deployment pipeline is created.
- No CodeDeploy application is created.
- No ECS deployment is performed.
- No task definition is registered.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No deployment pipeline, CodeDeploy application, ECS deployment or AWS
resource was created by this document.