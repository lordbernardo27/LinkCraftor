# LinkCraftor Infrastructure Health Management Architecture

## Phase

18.1.2 — Infrastructure Health Management

## Status

DESIGN BASELINE — Not deployed

## Selected AWS Services

- Amazon CloudWatch.
- AWS Systems Manager.
- AWS Health Dashboard and events where applicable.
- Amazon EventBridge.

## Purpose

Infrastructure health management detects service degradation, failed
resources, unhealthy workloads and operational risks.

## Health Domains

Health management must cover:

- Compute.
- Containers.
- Load balancers.
- Databases.
- Storage.
- Queues.
- Network services.
- Edge services.
- Certificates.
- Backups.
- Deployments.
- Security controls.

## Requirements

Health status must define:

- Healthy.
- Degraded.
- Failed.
- Recovering.
- Maintenance.
- Unknown.

Every critical health state must have an owner and response procedure.

## Terraform Boundary

- No health monitor is created.
- No alarm is created.
- No event rule is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No health monitor, alarm, event rule or AWS resource was created by this
document.