# LinkCraftor Background Processing Compute Architecture

## Phase

8.1.5 — Background Processing Compute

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

Background processing compute executes work that does not need to remain
inside an active user request.

Background workloads may include:

- Large document processing.
- Website ingestion.
- Link analysis.
- Semantic enrichment.
- Content normalization.
- Index construction.
- Report generation.
- Cleanup and reconciliation.
- Retry processing.
- Long-running pipeline execution.

## Execution Model

Background jobs may run as:

- Long-running ECS worker services.
- Queue-driven Fargate tasks.
- Event-triggered Fargate tasks.
- Controlled batch-style processing tasks.

The execution model must be selected according to workload duration,
resource requirements, retry behavior and isolation needs.

## Network Placement

Background processing must run in private worker subnets:

- 10.10.64.0/20 in eu-west-1a.
- 10.10.80.0/20 in eu-west-1b.
- 10.10.96.0/20 in eu-west-1c.

Background tasks must not receive public IP addresses or direct public
inbound access.

## Job Controls

Every background job must have:

- A unique job identifier.
- An owning workspace or tenant where authorized.
- A defined input reference.
- A defined output reference.
- A maximum execution time.
- A retry policy.
- A cancellation policy.
- A terminal state.
- Failure evidence.
- Recovery behavior.

## Idempotency and Recovery

Background processing must be safe against:

- Duplicate delivery.
- Task interruption.
- Worker replacement.
- Network failure.
- Partial completion.
- Retry storms.
- Stale work items.
- Repeated submission.

Jobs must use idempotent processing or durable progress tracking where
repeated execution could cause corruption or duplicate results.

## Resource Protection

The platform must enforce:

- CPU limits.
- Memory limits.
- Maximum concurrent jobs.
- Per-tenant quotas.
- Queue back-pressure.
- Large-job isolation.
- Timeouts.
- Cancellation.
- Priority rules.
- Fair scheduling.

One customer or workspace must not consume all background processing
capacity.

## Data Access

Background tasks may access only approved:

- Object storage.
- Databases.
- Queues.
- Secrets.
- Key-management services.
- Internal APIs.
- External services through controlled egress.

Access must be granted through task identity and explicit network rules.

## Observability

The system must capture:

- Job lifecycle events.
- Processing duration.
- Queue wait time.
- Retry behavior.
- Failure causes.
- Resource utilization.
- Output status.
- Dead-letter or quarantine status.
- Tenant and workspace attribution where authorized.

## Environment Isolation

Development background processing must remain separate from:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.
- Disaster recovery in us-east-1.
- Future expansion in af-south-1.

## Terraform Boundary

- No ECS service is created.
- No Fargate task is launched.
- No queue is created.
- No scheduler is created.
- No task definition is registered.
- No IAM role is created.
- No security group is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No background-processing service, task, queue, scheduler, task definition,
IAM role, security group or other AWS compute resource was created by this
document.