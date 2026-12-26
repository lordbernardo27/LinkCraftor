# LinkCraftor Vertical Scaling Architecture

## Phase

15.1.3 — Vertical Scaling

## Status

DESIGN BASELINE — Not deployed

## Purpose

Vertical scaling adjusts CPU, memory or task resource allocation when
horizontal scaling alone is insufficient or inefficient.

## Requirements

Vertical changes must define:

- CPU allocation.
- Memory allocation.
- Ephemeral storage.
- Workload profile.
- Maximum resource size.
- Cost impact.
- Deployment method.
- Rollback method.
- Validation evidence.

## Safety

Vertical scaling must not:

- Hide inefficient workloads.
- Cause task placement failure.
- Exceed account or service limits.
- Create unreviewed cost increases.
- Replace required horizontal scaling.

## Container Relationship

Vertical scaling changes must be reflected in versioned task definitions
and validated before deployment.

## Terraform Boundary

- No task definition is registered.
- No service is updated.
- No resource size is changed.
- No deployment is performed.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No vertical-scaling change, task definition or AWS resource was created by
this document.