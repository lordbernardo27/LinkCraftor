# LinkCraftor Infrastructure Metrics Architecture

## Phase

17.1.1 — Infrastructure Metrics

## Status

DESIGN BASELINE — Not deployed

## Selected AWS Services

- Amazon CloudWatch Metrics.
- Amazon ECS metrics.
- Amazon RDS and storage metrics where applicable.
- Environment: DEVELOPMENT.
- Primary region: eu-west-1.

## Purpose

Infrastructure metrics provide measurable evidence of health, capacity,
performance, failure and cost behavior.

## Metric Categories

Metrics must cover:

- Compute.
- Containers.
- Load balancers.
- Databases.
- Storage.
- Queues.
- Network services.
- Edge services.
- Deployment activity.
- Backup and recovery.
- Security events.

## Requirements

Metrics must have:

- A defined owner.
- A unit.
- A collection source.
- A retention class.
- A threshold or interpretation.
- An environment label.
- A service label.
- A tenant label where authorized.

## Security

Metrics must not expose secrets or unnecessary customer-private data.

## Terraform Boundary

- No metric alarm is created.
- No dashboard is created.
- No metric resource is configured.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No metric, alarm, dashboard or observability resource was created by this
document.