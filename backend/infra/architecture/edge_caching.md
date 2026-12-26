# LinkCraftor Edge Caching Architecture

## Phase
7.1.4 — Edge Caching

## Status
DESIGN BASELINE — Not deployed

## Selected AWS Service

- Provider: AWS
- Edge caching service: Amazon CloudFront
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1
- Domain: linkcraftor.com

## Purpose

Edge caching reduces origin load and improves response speed by serving
approved content from CloudFront edge locations.

Caching must never expose customer-private, workspace-private or
identity-specific content.

## Cacheability Classes

### Class A — Strongly Cacheable

Suitable for long-lived caching:

- Versioned JavaScript.
- Versioned CSS.
- Images.
- Fonts.
- Public documentation.
- Immutable public downloads.
- Content with a unique versioned path.

Recommended behavior:

- Long TTL.
- Immutable cache-control where appropriate.
- Versioned filenames or paths.
- No emergency invalidation dependency.

### Class B — Conditionally Cacheable

Requires explicit policy:

- Public HTML pages.
- Public catalog data.
- Public API responses.
- Public configuration.
- Semi-static documentation.

The policy must define:

- TTL.
- Cache key.
- Query-string behavior.
- Header behavior.
- Cookie behavior.
- Authentication impact.
- Invalidation requirements.

### Class C — Not Cacheable by Default

The following must not be cached by default:

- Authenticated API responses.
- Workspace-specific content.
- Customer uploads.
- Private documents.
- Billing information.
- Job status.
- User profiles.
- Personalized responses.
- Secrets.
- Security-sensitive responses.

## Cache Key Design

Cache keys must include only the request attributes that materially
change the response.

Potential attributes include:

- Path.
- Approved query parameters.
- Required language or version parameter.
- Approved content-negotiation headers.

The cache key must not include unnecessary high-cardinality values.

Authorization headers, session cookies and tenant identifiers must not
be ignored when they affect response authorization.

## Request Forwarding

CloudFront must forward only the headers, cookies and query parameters
required by the origin.

The implementation must avoid:

- Forwarding all headers by default.
- Forwarding all cookies by default.
- Caching responses that vary by authorization.
- Creating cache fragmentation through unnecessary parameters.
- Leaking identity-specific responses between users.

## Response Headers

Cached responses must define appropriate:

- Cache-Control.
- Content-Type.
- Content-Encoding.
- ETag.
- Last-Modified.
- Security headers.
- CORS headers where required.

Security headers must remain consistent across cached responses.

## TTL Strategy

TTL values must be based on content behavior.

- Immutable versioned assets: long TTL.
- Public semi-static content: controlled TTL.
- Frequently changing content: short TTL or no cache.
- Authenticated content: no cache by default.
- Emergency-sensitive content: short TTL or explicit invalidation.

TTL changes require reviewed configuration changes.

## Cache Invalidation

Invalidation must not be the normal mechanism for every deployment.

Preferred order:

1. Publish versioned asset paths.
2. Update the application reference to the new version.
3. Verify edge delivery.
4. Use targeted invalidation only when necessary.

Invalidation controls are addressed in Phase 7.1.9.

## Origin Protection

Caching must not bypass origin authorization.

- Private S3 origins remain private.
- Application origins validate authorization.
- CloudFront does not replace application authentication.
- Cache policies must not expose private responses.
- Direct origin access must be restricted where required.

## Multi-Environment Isolation

Development cache policies, distributions and origins must remain
separate from:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.
- Disaster recovery in us-east-1.
- Future expansion in af-south-1.

A development cache must never serve production or customer data.

## Monitoring

The implementation must monitor:

- Cache hit ratio.
- Cache miss ratio.
- Origin request volume.
- Error responses.
- Stale content.
- Unexpected cache keys.
- Cache poisoning indicators.
- Data leakage indicators.
- Invalidation frequency.
- Distribution cost.

## Cache Failure Behavior

If the origin is unavailable:

- Public assets may use approved stale behavior where safe.
- Authenticated or sensitive responses must fail safely.
- Errors must not be cached indefinitely.
- Origin failures must be observable.
- Recovery must restore normal cache behavior.

## Terraform Boundary

- No CloudFront cache policy is created.
- No CloudFront distribution is created.
- No origin request policy is created.
- No behavior is configured.
- No invalidation is issued.
- No DNS record is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No cache policy, cache behavior, CloudFront distribution, invalidation
or other edge-caching resource was created by this document.