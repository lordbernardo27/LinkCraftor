# LinkCraftor Infrastructure Dashboards Architecture

## Phase

17.1.6 — Infrastructure Dashboards

## Status

DESIGN BASELINE — Not deployed

## Selected AWS Service

- Amazon CloudWatch Dashboards.

## Purpose

Infrastructure dashboards provide visible operational status for LinkCraftor
platform services and dependencies.

## Dashboard Classes

Dashboards should cover:

- Executive platform health.
- Public edge.
- Backend API.
- Universal runtime.
- Workers.
- Databases.
- Storage.
- Queues.
- Deployments.
- Security.
- Backups and recovery.
- Cost and capacity.

## Requirements

Dashboards must show:

- Current health.
- Trend history.
- Active incidents.
- Capacity.
- Error rates.
- Latency.
- Queue age.
- Deployment state.
- Recovery state.
- Environment and region.

## Environment Separation

Development dashboards must not mix production data or credentials.

## Terraform Boundary

- No dashboard is created.
- No metric is changed.
- No widget is configured.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No dashboard, widget, metric or AWS resource was created by this document.