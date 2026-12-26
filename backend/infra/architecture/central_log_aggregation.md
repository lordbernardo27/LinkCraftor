# LinkCraftor Central Log Aggregation Architecture

## Phase

17.1.5 — Central Log Aggregation

## Status

DESIGN BASELINE — Not deployed

## Purpose

Central log aggregation provides a consistent operational view across
LinkCraftor services and environments.

## Aggregation Scope

Central aggregation may include:

- Application logs.
- Infrastructure logs.
- Security logs.
- Audit events.
- Deployment logs.
- Database logs.
- Network logs.
- Recovery logs.

## Separation

Logs must remain logically separated by:

- Environment.
- Account.
- Region.
- Service.
- Data classification.
- Retention class.

## Access

Log access must use:

- Least privilege.
- Environment-specific permissions.
- Read-only investigation roles where possible.
- Audited administrative access.
- Restricted export permissions.

## Processing

Aggregation may support:

- Search.
- Filtering.
- Correlation.
- Redaction.
- Alerting.
- Retention.
- Export to approved analysis systems.

## Terraform Boundary

- No central log group is created.
- No log pipeline is created.
- No subscription is created.
- No export is configured.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No aggregation pipeline, log group, subscription or AWS resource was
created by this document.