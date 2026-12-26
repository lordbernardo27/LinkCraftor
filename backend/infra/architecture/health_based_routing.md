# LinkCraftor Health-Based Routing Architecture

## Phase

13.1.5 — Health-Based Routing

## Status

DESIGN BASELINE — Not deployed

## Purpose

Health-based routing ensures traffic is sent only to targets that are
ready and able to serve the requested workload.

## Health Signals

Health evaluation may include:

- Load-balancer target health.
- Container health checks.
- Application readiness.
- Dependency checks.
- Database connectivity.
- Queue or runtime availability.
- Synthetic endpoint checks.

## Health Requirements

Health checks must:

- Use the correct protocol.
- Use an approved path.
- Verify meaningful readiness.
- Avoid exposing sensitive details.
- Have defined intervals and thresholds.
- Trigger replacement or failover where appropriate.
- Be monitored and auditable.

## Failure Behavior

Unhealthy targets must be:

- Removed from rotation.
- Replaced or recovered.
- Prevented from receiving new work.
- Monitored until healthy.
- Returned to service only after validation.

## Terraform Boundary

- No health check is created.
- No target group is created.
- No failover is activated.
- No alarm is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No health check, target group, alarm, failover or routing resource was
created by this document.