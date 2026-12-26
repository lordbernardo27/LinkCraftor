# LinkCraftor Rate Limiting Integration Architecture

## Phase

13.1.7 — Rate Limiting Integration

## Status

DESIGN BASELINE — Not deployed

## Purpose

Rate limiting protects public and internal services from abuse,
accidental overload and unfair resource consumption.

## Rate-Limit Layers

Rate limiting may be applied through:

- AWS WAF rate-based rules.
- CloudFront controls.
- Application API limits.
- Tenant quotas.
- Workspace quotas.
- Queue admission control.
- Worker concurrency limits.

## Rate-Limit Dimensions

Limits may consider:

- Source identity.
- Authenticated account.
- Tenant.
- Workspace.
- API key.
- Endpoint.
- HTTP method.
- Request size.
- Workload type.
- Priority class.

## Requirements

Rate limiting must:

- Fail safely.
- Return controlled responses.
- Avoid exposing sensitive information.
- Support trusted internal traffic where approved.
- Be observable.
- Be adjustable through reviewed changes.
- Protect legitimate users from noisy neighbors.

## Relationship to Authentication

Rate limiting does not replace:

- Authentication.
- Authorization.
- Tenant isolation.
- WAF protection.
- Application validation.

## Terraform Boundary

- No rate-limit rule is created.
- No WAF rule is created.
- No API gateway limit is created.
- No application limit is activated.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No rate-limit rule, quota, WAF configuration or traffic-control resource
was created by this document.