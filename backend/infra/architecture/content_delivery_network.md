# LinkCraftor Content Delivery Network Architecture

## Phase
7.1.2 — Content Delivery Network

## Status
DESIGN BASELINE — Not deployed

## Selected AWS Service

- Provider: AWS
- Selected CDN: Amazon CloudFront
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1
- Domain: linkcraftor.com

## Purpose

Amazon CloudFront will provide LinkCraftor with a globally distributed
edge-delivery layer for approved public content and edge services.

The CDN is intended to improve:

- Global response latency.
- Static asset delivery.
- Edge availability.
- Origin shielding.
- TLS termination readiness.
- Integration with AWS WAF and DDoS protection.
- Controlled public access to approved origins.

## CDN Scope

Potential CloudFront-delivered content includes:

- Public static assets.
- Documentation.
- Public frontend resources.
- Approved public API responses where caching is safe.
- Approved public downloads.
- Public edge services.

Private APIs, workers, databases and internal runtime services must not
be exposed directly through CloudFront.

## Origin Requirements

CloudFront origins must be explicitly approved.

Potential origins include:

- Amazon S3 for public static assets.
- Approved internet-facing load balancers.
- Approved edge service origins.
- Other AWS origins authorized by a later design.

CloudFront must not use private workload instances or private database
endpoints as direct public origins.

## Origin Access

For S3 origins:

- Use Origin Access Control where supported.
- Keep the S3 bucket private.
- Prevent direct public bucket access.
- Permit access only through the approved CloudFront distribution.

For application origins:

- Restrict origin access to CloudFront or the approved edge path.
- Prevent direct public access where origin protection is required.
- Use security groups, trusted headers and application authorization.
- Do not treat CloudFront as a replacement for authentication.

## Distribution Architecture

The target architecture may use separate distributions for:

- Public application assets.
- Documentation.
- Public API traffic.
- Customer-facing downloads.
- Environment-specific edge services.

Development, staging and production distributions must remain separate.

## Caching Boundaries

Caching must be classified by content type.

### Cacheable

Potentially cacheable:

- Versioned static files.
- Images.
- JavaScript and CSS assets.
- Public documentation.
- Public immutable downloads.

### Conditionally Cacheable

Requires explicit policy:

- Public API responses.
- Public catalog data.
- Semi-static configuration.
- Public pages with controlled freshness.

### Not Cacheable by Default

- Authenticated responses.
- Workspace-specific content.
- Customer documents.
- Private API responses.
- Upload results.
- Runtime job status.
- Secrets or security-sensitive responses.

CloudFront must not cache tenant-private or identity-specific content
without an explicit, reviewed cache policy.

## Request and Response Controls

The final distribution must define:

- Allowed HTTP methods.
- Forwarded headers.
- Query-string behavior.
- Cookie behavior.
- Compression.
- Response headers.
- Cache key policy.
- Origin request policy.
- Error responses.
- Rate-limiting integration.

Sensitive identity or authorization headers must not be cached or
forwarded unnecessarily.

## Regional Architecture

The primary operational region is:

- eu-west-1

The disaster-recovery region is:

- us-east-1, deferred

The future expansion region is:

- af-south-1, deferred

CloudFront is globally distributed, but its origins remain subject to
the approved regional architecture.

## Security Integration

CloudFront must later integrate with:

- Route 53 public DNS.
- Edge TLS termination.
- AWS WAF.
- AWS Shield or approved DDoS protection.
- Origin protection.
- CloudFront access logging.
- Application authentication and authorization.

These integrations are addressed in subsequent Phase 7 steps.

## Environment Isolation

Development CloudFront distributions, origins, certificates, policies
and logs must remain separate from:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.
- Disaster recovery in us-east-1.
- Future expansion in af-south-1.

## Cost and Operational Controls

The implementation must monitor:

- Requests.
- Data transfer.
- Cache hit ratio.
- Origin load.
- Error rates.
- Distribution cost.
- Invalidations.
- Unexpected public traffic.

CloudFront caching should reduce origin load without caching private
customer content incorrectly.

## Terraform Boundary

- No CloudFront distribution is created.
- No origin is configured.
- No cache policy is created.
- No origin request policy is created.
- No CloudFront certificate association is created.
- No Route 53 record is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No CloudFront distribution, origin, cache policy, origin request policy,
edge behavior, certificate association or public DNS record was created by
this document.