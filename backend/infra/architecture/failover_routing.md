# LinkCraftor Failover Routing Architecture

## Phase

13.1.8 — Failover Routing

## Status

DESIGN BASELINE — Not deployed

## Purpose

Failover routing directs traffic away from an unhealthy service or
Availability Zone while preserving safe recovery behavior.

## Failover Layers

Failover may apply at:

- Load-balancer target level.
- ECS service level.
- Availability-Zone level.
- CloudFront origin level.
- Route 53 endpoint level.
- Regional level after disaster-recovery infrastructure exists.

## Requirements

Failover must define:

- Health signal.
- Trigger.
- Target destination.
- Recovery condition.
- Traffic-drain behavior.
- Data consistency requirements.
- Operator notification.
- Rollback procedure.
- Verification evidence.

## Regional Failover

Regional failover to us-east-1 remains deferred until the disaster-recovery
region is operational, tested and separately approved.

Future expansion in af-south-1 also remains deferred.

## Safety

Failover must not send development traffic to production or expose
unverified origins.

## Terraform Boundary

- No failover record is created.
- No origin group is created.
- No health check is created.
- No route is changed.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No failover route, origin group, health check or traffic-management
resource was created by this document.