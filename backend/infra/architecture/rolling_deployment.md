# LinkCraftor Rolling Deployment Architecture

## Phase

14.1.6 — Rolling Deployment

## Status

DESIGN BASELINE — Not deployed

## Purpose

Rolling deployment replaces running service tasks gradually while
maintaining approved healthy capacity.

## Requirements

Rolling deployments must define:

- Minimum healthy capacity.
- Maximum deployment capacity.
- Health checks.
- Drain behavior.
- Replacement order.
- Deployment timeout.
- Failure threshold.
- Rollback procedure.

## Safety

A rolling deployment must stop when:

- Health checks fail.
- Error rates exceed the threshold.
- Latency becomes unacceptable.
- Capacity falls below the safe minimum.
- Dependencies become incompatible.
- The candidate artifact is invalid.

## Workload Types

Rolling deployment may be appropriate for:

- Backend APIs.
- Universal runtime services.
- Long-running workers.
- Internal services.

Stateful services require separate migration and recovery planning.

## Terraform Boundary

- No rolling deployment is performed.
- No ECS service is updated.
- No task definition is registered.
- No target is drained.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No rolling deployment, service update, task definition or AWS resource was
created by this document.