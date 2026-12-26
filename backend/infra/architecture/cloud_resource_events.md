# LinkCraftor Cloud Resource Events Architecture

## Phase

17.1.4 — Cloud Resource Events

## Status

DESIGN BASELINE — Not deployed

## Selected AWS Services

- AWS CloudTrail.
- Amazon EventBridge.
- Amazon CloudWatch Events and metrics.

## Purpose

Cloud resource events provide visibility into infrastructure changes,
service failures, deployments, access events and recovery actions.

## Event Categories

The architecture must capture where applicable:

- Resource creation.
- Resource modification.
- Resource deletion.
- IAM changes.
- Network changes.
- Deployment events.
- Backup events.
- Database events.
- Scaling events.
- Security events.
- Service-health events.

## Requirements

Events must include:

- Event source.
- Event type.
- Actor.
- Resource.
- Region.
- Environment.
- Timestamp.
- Result.
- Correlation reference.

## Security

Event records must be protected from unauthorized modification or deletion.

## Terraform Boundary

- No CloudTrail trail is created.
- No EventBridge rule is created.
- No event target is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No event trail, rule, target or cloud-observability resource was created by
this document.