# LinkCraftor API Routing Architecture

## Phase

13.1.3 — API Routing

## Status

DESIGN BASELINE — Not deployed

## Purpose

API routing directs requests to the correct backend API service while
preserving authentication, authorization and tenant boundaries.

## Routing Layers

Routing may use:

- CloudFront behaviors.
- Application Load Balancer listener rules.
- Host-based routing.
- Path-based routing.
- API version routing.
- Internal service discovery.

## Routing Requirements

API routing must define:

- Approved hostnames.
- Approved paths.
- HTTP methods.
- API versions.
- Authentication requirements.
- Target services.
- Health behavior.
- Error behavior.
- Rate-limit relationship.
- Audit evidence.

## Security

Routing must not:

- Bypass AWS WAF where required.
- Expose private task addresses.
- Route across environments.
- Allow tenant authorization bypass.
- Send authenticated responses through unsafe caches.

## Versioning

API versions must support controlled migration, rollback and deprecation.
Old versions must not be removed before dependent consumers are migrated.

## Terraform Boundary

- No routing rule is created.
- No listener is created.
- No target group is created.
- No CloudFront behavior is created.
- No DNS record is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No API route, listener rule, target group, CloudFront behavior or routing
resource was created by this document.