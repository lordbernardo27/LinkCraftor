# LinkCraftor Operational Automation Architecture

## Phase

18.1.9 — Operational Automation

## Status

DESIGN BASELINE — Not deployed

## Selected AWS Services

- AWS Systems Manager Automation where approved.
- Amazon EventBridge.
- AWS Lambda or ECS tasks where a separate approved automation design
  requires them.
- Amazon CloudWatch.

## Purpose

Operational automation performs safe, repeatable, auditable operational
actions without relying on manual intervention for every event.

## Automation Candidates

Potential automation includes:

- Unhealthy task replacement.
- Failed backup alerts.
- Certificate-expiry alerts.
- Log-retention actions.
- Capacity notifications.
- Safe service restart.
- Recovery validation.
- Drift detection.
- Incident enrichment.

## Requirements

Automation must define:

- Trigger.
- Scope.
- Permissions.
- Preconditions.
- Action.
- Safety guard.
- Idempotency.
- Failure behavior.
- Approval boundary.
- Audit evidence.

## Prohibited Automation

Automation must not perform unreviewed:

- Destructive deletion.
- Production traffic shifts.
- Credential exposure.
- Cross-environment changes.
- Database restoration.
- Security-policy weakening.

## Terraform Boundary

- No automation document is created.
- No automation is executed.
- No event rule is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No operational automation, event rule, workflow or AWS resource was
created by this document.