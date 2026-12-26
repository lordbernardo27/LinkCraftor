# LinkCraftor High-Availability Architecture

## Phase

16.1.1 — High-Availability Architecture

## Status

DESIGN BASELINE — Not deployed

## Purpose

High availability keeps critical LinkCraftor services operational during
single-component, task, Availability Zone or managed-service failures.

## Availability Principles

Critical services must use:

- Multiple Availability Zones.
- Health-based replacement.
- Managed services where appropriate.
- Redundant compute capacity.
- Durable state storage.
- Automated recovery.
- Monitored failure signals.
- Controlled degradation.

## Critical Services

High-availability planning applies to:

- Public edge.
- Backend APIs.
- Universal runtime.
- Workers.
- Databases.
- Storage.
- Queues.
- Authentication dependencies.
- Observability services.

## Failure Isolation

A failure in one service or Availability Zone must not unnecessarily
disable unrelated services or environments.

## Recovery

Every critical service must define:

- Failure signal.
- Recovery action.
- Owner.
- Expected impact.
- Validation.
- Escalation.
- Evidence retention.

## Terraform Boundary

- No redundant service is created.
- No failover is activated.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No high-availability resource, service, failover or AWS resource was
created by this document.