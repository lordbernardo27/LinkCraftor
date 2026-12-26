# LinkCraftor Container Image Registry Architecture

## Phase

9.1.1 — Container Image Registry

## Status

DESIGN BASELINE — Not deployed

## Selected AWS Service

- Provider: AWS
- Container registry: Amazon Elastic Container Registry
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1

## Purpose

Amazon ECR provides private storage for LinkCraftor container images used
by ECS on AWS Fargate.

## Registry Requirements

The registry must:

- Remain private.
- Use environment-specific repositories.
- Enforce immutable image tags.
- Store images by digest.
- Support vulnerability scanning.
- Restrict push and pull permissions.
- Record image provenance.
- Support lifecycle policies.
- Prevent unauthorized public access.

## Repository Separation

Repositories must remain separated by:

- Environment.
- Application.
- Universal runtime.
- Worker type.
- Scheduled workload.
- Supporting platform service.

Development repositories must not be used by production workloads.

## Access

ECR access must use:

- Dedicated deployment identities.
- ECS task execution roles.
- Least-privilege IAM.
- Separate push and pull permissions.
- Audited access.
- No long-term credentials in source code or containers.

## Terraform Boundary

- No ECR repository is created.
- No repository policy is created.
- No container image is pushed.
- No lifecycle policy is applied.
- No registry scanning is configured.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No ECR repository, image, policy, lifecycle rule or registry resource was
created by this document.