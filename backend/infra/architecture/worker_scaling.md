# LinkCraftor Worker Scaling Architecture

## Phase

15.1.4 — Worker Scaling

## Status

DESIGN BASELINE — Not deployed

## Purpose

Worker scaling adjusts asynchronous processing capacity according to queue
volume, queue age and workload priority.

## Scaling Signals

Worker scaling may use:

- Queue depth.
- Oldest message age.
- Processing duration.
- Job arrival rate.
- Task utilization.
- Failure rate.
- Retry volume.
- Tenant quotas.

## Requirements

Worker scaling must support:

- Per-queue limits.
- Per-tenant fairness.
- Priority workloads.
- Back-pressure.
- Dead-letter handling.
- Maximum task counts.
- Scale-in protection for active jobs.
- Graceful shutdown.

## Protection

Worker scaling must not allow one workload to consume all processing
capacity or create retry storms.

## Terraform Boundary

- No worker service is created.
- No scaling policy is created.
- No queue is created.
- No task is launched.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No worker scaling policy, service, queue, task or AWS resource was created
by this document.