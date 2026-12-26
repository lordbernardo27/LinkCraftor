# LinkCraftor Scheduled Processing Compute Architecture

## Phase

8.1.6 — Scheduled Processing Compute

## Status

DESIGN BASELINE — Not deployed

## Environment

- Provider: AWS
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1
- Scheduling service: Amazon EventBridge Scheduler or EventBridge Rules
- Compute service: Amazon ECS on AWS Fargate
- Worker tier: Private worker subnets

## Purpose

Scheduled processing compute runs approved LinkCraftor jobs at defined
times or intervals without requiring an active user request.

Scheduled workloads may include:

- Periodic reconciliation.
- Scheduled website processing.
- Maintenance jobs.
- Retention and cleanup.
- Report generation.
- Retry recovery.
- Index refresh.
- Health verification.
- Cost and usage aggregation.

## Scheduling Model

The intended path is:

1. An approved schedule is defined.
2. EventBridge triggers the authorized target.
3. ECS starts the approved Fargate task or service action.
4. The task obtains its workload through an authorized queue or input.
5. The task performs idempotent processing.
6. The task records completion or failure.
7. Monitoring records the execution evidence.

## Network Placement

Scheduled tasks must use private worker subnets:

- 10.10.64.0/20 in eu-west-1a.
- 10.10.80.0/20 in eu-west-1b.
- 10.10.96.0/20 in eu-west-1c.

Scheduled tasks must not receive public IPv4 addresses or direct public
inbound access.

## Schedule Governance

Every schedule must define:

- Schedule name.
- Environment.
- Owner.
- Purpose.
- Time zone or UTC requirement.
- Frequency.
- Start and end conditions.
- Maximum concurrency.
- Retry policy.
- Failure destination.
- Disable procedure.
- Review date.

Schedules must not be created without an owning service and documented
business purpose.

## Execution Safety

Scheduled processing must support:

- Idempotency.
- Duplicate-trigger protection.
- Missed-schedule handling.
- Overlapping-run prevention.
- Execution timeout.
- Graceful shutdown.
- Retry limits.
- Failure notification.
- Safe manual rerun.
- Audit evidence.

A new schedule must not create uncontrolled concurrent processing.

## Security

Scheduled tasks must use:

- Dedicated task roles.
- Least-privilege permissions.
- Private network paths.
- Approved security groups.
- Approved service endpoints.
- No embedded credentials.
- No public inbound access.
- Secrets retrieved through approved mechanisms.

## Capacity and Fairness

Scheduled workloads must not consume capacity required by interactive,
API or customer-priority workloads.

Controls must include:

- Reserved capacity where required.
- Maximum concurrent executions.
- Priority classification.
- Queue-based back-pressure.
- Per-workload limits.
- Execution duration monitoring.
- Failure isolation.

## Observability

The implementation must record:

- Schedule invocation.
- Target task identifier.
- Start time.
- Completion time.
- Execution result.
- Retry count.
- Failure reason.
- Missed or delayed invocations.
- Concurrent execution count.
- Resource utilization.

## Environment Isolation

Development schedules and targets must remain separate from:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.
- Disaster recovery in us-east-1.
- Future expansion in af-south-1.

A development schedule must never invoke a production task or service.

## Terraform Boundary

- No EventBridge schedule is created.
- No EventBridge rule is created.
- No ECS task is launched.
- No ECS service is created.
- No task definition is registered.
- No IAM role is created.
- No security group is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No schedule, EventBridge rule, Fargate task, ECS service, task definition,
IAM role, security group or other scheduled-processing resource was created
by this document.