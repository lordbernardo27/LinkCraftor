# LinkCraftor Compute Resource Isolation Architecture

## Phase

8.1.8 — Compute Resource Isolation

## Status

DESIGN BASELINE — Not deployed

## Environment

- Provider: AWS
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1
- Compute runtime: Amazon ECS on AWS Fargate
- VPC CIDR: 10.10.0.0/16

## Purpose

Compute resource isolation prevents one service, workload, tenant or
environment from gaining unauthorized access to another workload or
consuming all shared compute capacity.

## Isolation Boundaries

The following compute domains must remain separately controlled:

- Frontend delivery.
- Backend API services.
- Universal runtime services.
- Worker services.
- Background processing.
- Scheduled processing.
- Management services.
- Development, testing, staging and production environments.

## Network Isolation

Compute workloads must use private subnets unless a separately approved
exception exists.

Private compute placement includes:

- Application subnets for API and application services.
- Worker subnets for workers and background processing.
- Data subnets for databases and persistent state.

Compute tasks must not receive public IPv4 addresses by default.

## ECS Isolation

Development must use environment-specific:

- ECS cluster.
- ECS services.
- Task definitions.
- Task roles.
- Task execution roles.
- Security groups.
- Service-discovery configuration.
- Logging configuration.
- Deployment permissions.

Production resources must not reuse development runtime resources.

## Service Isolation

Separate ECS services or task definitions must be used where workloads
differ in:

- Trust boundary.
- Data sensitivity.
- CPU or memory requirements.
- Scaling behavior.
- Failure impact.
- Tenant access.
- Processing duration.
- Deployment lifecycle.

Workers must not be placed in the same service boundary as public API
tasks merely for convenience.

## Identity Isolation

Every service must use a dedicated least-privilege task role.

Task roles must not provide:

- Unnecessary database access.
- Unrestricted object-storage access.
- Unrestricted queue access.
- Cross-environment access.
- Administrative privileges.
- Access to unrelated tenant data.

Long-term AWS access keys must not be stored in containers or task
definitions.

## Tenant and Workload Isolation

The platform must prevent cross-tenant and cross-workspace access through:

- Application authorization.
- Service identity validation.
- Data-layer authorization.
- Per-workload limits.
- Queue and task attribution.
- Explicit ownership metadata.
- Audit evidence.

Network isolation alone is not sufficient for tenant isolation.

## Resource Fairness

Compute capacity must protect against noisy-neighbor behavior through:

- CPU limits.
- Memory limits.
- Maximum task counts.
- Per-service quotas.
- Per-tenant concurrency limits.
- Queue back-pressure.
- Priority rules.
- Admission control.
- Capacity alarms.

## Communication Rules

Service communication must use:

- Private DNS.
- Approved internal service discovery.
- Security-group references.
- Explicit ports and protocols.
- Authorized task identities.

Broad unrestricted east-west communication is not authorized.

## Environment Isolation

Development compute must remain separate from:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.
- Disaster recovery in us-east-1.
- Future expansion in af-south-1.

## Terraform Boundary

- No ECS cluster is created.
- No ECS service is created.
- No task definition is registered.
- No task role is created.
- No security group is created.
- No service-discovery resource is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No compute cluster, service, task definition, identity, security group,
network association or other compute resource was created by this document.