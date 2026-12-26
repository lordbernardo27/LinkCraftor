# LinkCraftor Service Routing Architecture

## Phase

13.1.4 — Service Routing

## Status

DESIGN BASELINE — Not deployed

## Purpose

Service routing directs authorized internal requests to the correct
LinkCraftor service.

## Routing Mechanisms

Internal service routing may use:

- Private Route 53 records.
- AWS Cloud Map.
- Internal Application Load Balancers.
- Security-group references.
- Explicit service ports.
- Service identity validation.

## Requirements

Each service route must define:

- Service name.
- Environment.
- Region.
- Owner.
- Target service.
- Port and protocol.
- Health behavior.
- Authorization requirement.
- Failure behavior.
- Retirement procedure.

## Boundaries

Service routing must not permit:

- Public access to internal services.
- Cross-environment calls by default.
- Direct database access from public edge components.
- Unrestricted east-west communication.
- Tenant-boundary bypass.

## Terraform Boundary

- No service route is created.
- No Cloud Map service is created.
- No internal load balancer is created.
- No DNS record is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No service route, DNS record, Cloud Map service, load balancer or routing
resource was created by this document.