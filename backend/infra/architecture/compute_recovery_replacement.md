# LinkCraftor Compute Recovery and Replacement Architecture

## Phase

8.1.9 — Compute Recovery and Replacement

## Status

DESIGN BASELINE — Not deployed

## Environment

- Provider: AWS
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1
- Compute runtime: Amazon ECS on AWS Fargate
- Availability Zones: eu-west-1a, eu-west-1b, eu-west-1c

## Purpose

Compute recovery and replacement ensure that failed, unhealthy or
outdated compute tasks can be replaced without permanently losing service
capacity or processing state.

## Stateless Compute Principle

API, runtime and worker containers should remain stateless wherever
possible.

Durable state must be stored in approved managed services rather than
inside the container filesystem.

Containers must not be treated as the permanent storage location for:

- Customer documents.
- Job state.
- Pipeline state.
- Authentication state.
- Runtime metadata.
- Recovery checkpoints.

## Health-Based Replacement

Compute services must define:

- Container health checks.
- Service health checks.
- Startup validation.
- Readiness checks.
- Liveness checks.
- Failure thresholds.
- Graceful shutdown behavior.
- Replacement behavior.

Unhealthy tasks must be removed from service and replaced through the
approved ECS service lifecycle.

## Availability-Zone Recovery

Critical compute services must support distribution across multiple
Availability Zones.

The target development placement includes:

- eu-west-1a.
- eu-west-1b.
- eu-west-1c.

A single-task or single-AZ dependency is not the target architecture for
critical services.

## Task Failure Recovery

Task failure recovery must address:

- Container crashes.
- Out-of-memory termination.
- Health-check failure.
- Host or capacity failure.
- Network failure.
- Dependency failure.
- Deployment failure.
- Unexpected task exit.

Recovery must preserve job state and avoid unsafe duplicate processing.

## Worker Recovery

Workers must support:

- Idempotent processing.
- Retry limits.
- Visibility-timeout handling.
- Dead-letter handling.
- Checkpointing where required.
- Duplicate-delivery safety.
- Cancellation.
- Stale-job detection.
- Partial-failure recording.

A failed worker must not silently lose an accepted workload.

## Deployment Recovery

Deployments must support:

- Rolling replacement.
- Health-based deployment progression.
- Minimum healthy capacity.
- Graceful connection draining.
- Previous-version retention.
- Controlled rollback.
- Failed-deployment detection.
- Post-deployment verification.

A rollback must use a previously verified artifact.

## Recovery Evidence

Every recovery event must record:

- Service name.
- Environment.
- Task identifier.
- Failure reason.
- Detection timestamp.
- Replacement timestamp.
- Previous version.
- Replacement version.
- Workload impact.
- Recovery result.
- Follow-up action.

## Capacity Recovery

The compute platform must define behavior when capacity is unavailable.

Controls must include:

- Capacity alarms.
- Maximum task limits.
- Minimum healthy capacity.
- Back-pressure.
- Queue preservation.
- Workload prioritization.
- Controlled retry.
- Escalation procedures.

## Environment Isolation

Development recovery mechanisms must remain separate from:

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
- No deployment is performed.
- No task definition is registered.
- No autoscaling resource is created.
- No alarm is created.
- No recovery workflow is activated.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No compute task, service, deployment, recovery workflow, alarm,
autoscaling resource or other AWS compute resource was created by this
document.