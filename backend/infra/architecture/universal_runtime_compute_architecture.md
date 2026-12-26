# LinkCraftor Universal Runtime Compute Architecture

## Phase

8.1.3 — Universal Runtime Compute

## Status

DESIGN BASELINE — Not deployed

## Environment

- Provider: AWS
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1
- Compute model: Amazon ECS on AWS Fargate
- VPC CIDR: 10.10.0.0/16

## Purpose

Universal runtime compute provides isolated execution capacity for
LinkCraftor's reusable runtime services and processing capabilities.

Potential runtime workloads include:

- Universal document processing.
- Website processing.
- Linking execution.
- Semantic analysis.
- Runtime orchestration.
- Content transformation.
- Pipeline coordination.
- Approved customer workload execution.

## Compute Model

The baseline compute model is Amazon ECS on AWS Fargate.

Runtime services must use:

- Immutable container images.
- Versioned task definitions.
- Dedicated task roles.
- Private network placement.
- Explicit CPU and memory limits.
- Health checks.
- Structured logs.
- Controlled concurrency.
- Graceful shutdown.
- Environment-specific configuration.

## Network Placement

Runtime tasks must use private subnets.

Application-oriented runtime services may use:

- 10.10.16.0/20 in eu-west-1a.
- 10.10.32.0/20 in eu-west-1b.
- 10.10.48.0/20 in eu-west-1c.

Processing-oriented runtime services may use approved worker subnets:

- 10.10.64.0/20 in eu-west-1a.
- 10.10.80.0/20 in eu-west-1b.
- 10.10.96.0/20 in eu-west-1c.

Runtime tasks must not receive public IPv4 addresses by default.

## Runtime Isolation

Runtime services must remain separate from:

- Backend API services.
- Databases.
- Worker services with different trust boundaries.
- Scheduled jobs.
- Management services.
- Other environments.

Separate ECS services, task definitions, security groups and task roles
must be used where workload behavior or authorization differs.

## Workload Fairness

Runtime capacity must prevent one customer, tenant or workspace from
monopolizing shared resources.

Controls must include:

- Per-workload concurrency limits.
- CPU and memory limits.
- Queue or request admission control.
- Workload prioritization.
- Timeout enforcement.
- Cancellation handling.
- Fair scheduling.
- Runtime usage monitoring.

## Service Communication

Runtime services may communicate through:

- Private DNS.
- AWS Cloud Map where required.
- Approved internal load balancing.
- Security-group references.
- Approved queues and events.
- Authorized service identities.

Public DNS and public IP addresses must not be used for internal runtime
communication.

## Runtime Security

Runtime tasks must enforce:

- Least-privilege IAM.
- Tenant and workspace authorization.
- Input validation.
- Resource limits.
- Isolation between customer workloads.
- No embedded credentials.
- No secret values in logs.
- Controlled outbound connectivity.
- Approved service destinations only.

## Observability

Runtime compute must emit:

- Execution logs.
- Runtime metrics.
- Task health.
- Task restart events.
- Execution duration.
- Failure reasons.
- Queue or request latency.
- CPU and memory utilization.
- Workload identity metadata where authorized.

## Terraform Boundary

- No ECS cluster is created.
- No ECS service is created.
- No Fargate task is launched.
- No task definition is registered.
- No IAM role is created.
- No security group is created.
- No service-discovery namespace is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No universal runtime task, ECS service, cluster, task definition, IAM role,
security group or other runtime resource was created by this document.