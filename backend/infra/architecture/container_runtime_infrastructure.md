# LinkCraftor Container Runtime Infrastructure Architecture

## Phase

8.1.7 — Container Runtime Infrastructure

## Status

DESIGN BASELINE — Not deployed

## Environment

- Provider: AWS
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1
- Container runtime: Amazon ECS on AWS Fargate
- VPC CIDR: 10.10.0.0/16

## Purpose

Container runtime infrastructure provides the managed execution foundation
for LinkCraftor API, runtime, worker, background and scheduled services.

## Selected Runtime

Amazon ECS on AWS Fargate is the selected container runtime.

The baseline design uses:

- Environment-specific ECS cluster.
- Fargate task execution.
- Versioned task definitions.
- ECS services for continuously running workloads.
- Fargate RunTask for approved event-driven workloads.
- Private subnet placement.
- IAM task roles.
- CloudWatch logging and monitoring.
- Service discovery where required.

## Environment Cluster Boundary

Each isolated environment must use its own ECS cluster and associated
runtime controls.

Development runtime resources must not be shared with:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.

## Task Definition Standards

Every task definition must specify:

- Container image.
- Immutable image version.
- CPU allocation.
- Memory allocation.
- Port mappings.
- Health checks.
- Environment configuration.
- Secret references.
- Logging configuration.
- User and filesystem settings.
- Stop timeout.
- Restart behavior.
- Resource limits.
- IAM task role.
- IAM task execution role.

Secrets must not be embedded directly in task definitions.

## Network Standards

Containers must run in private subnets unless a separately approved
exception exists.

The runtime must use:

- Private IP addresses.
- Approved security groups.
- Approved route tables.
- Approved VPC endpoints.
- Controlled outbound connectivity.
- Internal DNS and service discovery.
- No direct public IP assignment by default.

## Service Types

The runtime must support distinct service patterns:

- Long-running ECS services.
- API services.
- Universal runtime services.
- Queue-consuming workers.
- Background processing services.
- Scheduled Fargate tasks.
- One-off controlled operational tasks.

Each service type must have a defined owner, lifecycle and resource policy.

## Container Image Boundary

Container image storage and promotion are addressed in Phase 9.

The runtime must consume only:

- Approved images.
- Immutable image versions.
- Scanned artifacts.
- Environment-approved releases.
- Artifacts with recorded provenance.

Unverified or mutable production image references are not accepted.

## Runtime Security

The container runtime must enforce:

- Least-privilege IAM.
- No long-term AWS credentials.
- Private network placement.
- Security-group isolation.
- Non-root execution where supported.
- Read-only filesystems where compatible.
- Resource limits.
- No privileged containers unless approved.
- No host-level access.
- Secret redaction in logs.

## Availability and Recovery

The runtime must support:

- Multi-AZ task placement.
- Health-based replacement.
- Graceful draining.
- Rolling deployment.
- Failed-task replacement.
- Previous-version rollback.
- Deployment health verification.
- Capacity protection.
- Service recovery evidence.

## Observability

The runtime must provide:

- Centralized container logs.
- ECS service health.
- Task health.
- CPU and memory metrics.
- Restart events.
- Deployment events.
- Exit reasons.
- Application health signals.
- Runtime alarms.
- Retention and access controls.

## Capacity and Fairness

Runtime capacity must protect shared platform availability through:

- CPU and memory limits.
- Service-level quotas.
- Maximum task counts.
- Per-workload limits.
- Tenant fairness controls.
- Priority policies.
- Back-pressure.
- Capacity alarms.
- Controlled scaling.

## Terraform Boundary

- No ECS cluster is created.
- No ECS service is created.
- No Fargate task is launched.
- No task definition is registered.
- No ECR repository is created.
- No container image is published.
- No IAM role is created.
- No security group is created.
- No CloudWatch log group is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No ECS cluster, ECS service, Fargate task, task definition, ECR
repository, container image, IAM role, security group, log group or other
container runtime resource was created by this document.