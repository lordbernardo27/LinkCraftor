# LinkCraftor Worker Compute Architecture

## Phase

8.1.4 — Worker Compute

## Status

DESIGN BASELINE — Not deployed

## Environment

- Provider: AWS
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1
- Compute model: Amazon ECS on AWS Fargate
- Worker tier: Private worker subnets
- VPC CIDR: 10.10.0.0/16

## Purpose

Worker compute executes asynchronous LinkCraftor workloads outside the
synchronous backend API request path.

Worker workloads may include:

- Queue consumption.
- Document processing.
- Website processing.
- Linking jobs.
- Semantic processing.
- Import and extraction jobs.
- Search and indexing work.
- Long-running pipeline stages.
- Retry and recovery processing.

## Network Placement

Worker tasks must use the private worker subnets:

- 10.10.64.0/20 in eu-west-1a.
- 10.10.80.0/20 in eu-west-1b.
- 10.10.96.0/20 in eu-west-1c.

Workers must:

- Receive no public IPv4 addresses by default.
- Accept no direct public ingress.
- Use private IP addressing.
- Use approved security groups.
- Use approved private endpoints.
- Use controlled outbound access.
- Remain distributed across Availability Zones where required.

## Queue and Event Consumption

Workers must consume work through approved managed interfaces, including:

- Amazon SQS.
- Amazon EventBridge.
- Approved internal service queues.
- Other explicitly approved event interfaces.

Workers must not poll arbitrary public endpoints for internal work.

## Worker Isolation

Separate worker services or task definitions must be used where workloads
have different:

- Data sensitivity.
- CPU requirements.
- Memory requirements.
- Processing duration.
- Retry behavior.
- Priority.
- Tenant boundaries.
- Failure impact.

Workers must not access databases or services unless their task role and
network policy explicitly authorize that access.

## Execution Controls

Worker execution must support:

- Idempotency.
- Visibility-timeout management.
- Retry limits.
- Dead-letter handling.
- Graceful shutdown.
- Work cancellation.
- Duplicate-delivery safety.
- Timeout enforcement.
- Partial-failure reporting.
- Safe recovery.

## Fairness and Capacity

Worker capacity must prevent one tenant or workload from monopolizing
shared processing resources.

Required controls include:

- Per-queue capacity limits.
- Per-tenant concurrency limits.
- Priority classes.
- Maximum task counts.
- Back-pressure.
- Queue-age monitoring.
- Resource quotas.
- Workload admission control.

## Security

Workers must use:

- Dedicated task roles.
- Least-privilege permissions.
- Private service communication.
- Approved secret retrieval.
- Encrypted data paths.
- No embedded AWS credentials.
- No public inbound access.
- No secret values in logs.

## Observability

Worker compute must record:

- Job identifier.
- Workspace or tenant identifier where authorized.
- Queue source.
- Task identifier.
- Start and completion timestamps.
- Processing duration.
- Retry count.
- Failure reason.
- Resource utilization.
- Final job state.

## Environment Isolation

Development workers must remain separate from:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.
- Disaster recovery in us-east-1.
- Future expansion in af-south-1.

## Terraform Boundary

- No ECS worker service is created.
- No Fargate task is launched.
- No task definition is registered.
- No queue is created.
- No event rule is created.
- No IAM role is created.
- No security group is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No worker service, Fargate task, task definition, queue, event rule,
security group, IAM role or other worker compute resource was created by
this document.