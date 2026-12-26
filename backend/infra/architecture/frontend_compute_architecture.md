# LinkCraftor Frontend Compute Architecture

## Phase

8.1.1 — Frontend Compute

## Status

DESIGN BASELINE — Not deployed

## Environment Binding

- Provider: AWS
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1
- Dedicated VPC CIDR: 10.10.0.0/16
- Public edge: Amazon CloudFront
- Static origin: Amazon S3
- Domain: linkcraftor.com

## Purpose

Frontend compute provides the user-facing LinkCraftor application
delivery layer.

The default frontend model is static frontend delivery through Amazon S3
and Amazon CloudFront. This avoids unnecessary long-running frontend
servers and provides globally distributed delivery through the approved
edge architecture.

## Primary Frontend Delivery Model

The primary frontend delivery path is:

1. Frontend source is built into versioned static assets.
2. The approved build artifact is validated.
3. Assets are stored in a private environment-specific S3 bucket.
4. CloudFront retrieves assets through Origin Access Control.
5. Route 53 directs the public hostname to CloudFront.
6. The browser loads the frontend from the approved public edge.
7. Authenticated API calls are sent to the approved API edge.

The S3 bucket must not be publicly accessible.

## Frontend Assets

Frontend artifacts may include:

- HTML.
- JavaScript.
- CSS.
- Images.
- Fonts.
- Public documentation assets.
- Versioned application bundles.
- Public frontend configuration that contains no secrets.

Frontend builds must not contain:

- AWS access keys.
- Private credentials.
- Database credentials.
- Signing secrets.
- Private tenant data.
- Unapproved internal service URLs.
- Server-side authorization logic that must remain confidential.

## CloudFront Integration

CloudFront is the approved public delivery edge.

The frontend distribution must integrate with:

- Amazon Route 53.
- AWS Certificate Manager.
- AWS WAF.
- AWS Shield Standard.
- Private S3 origin access.
- Edge caching policies.
- Cache invalidation controls.

CloudFront must not expose private application, worker or database
resources as frontend origins.

## S3 Origin Requirements

The frontend S3 bucket must:

- Be environment-specific.
- Block public access.
- Use encryption at rest.
- Use least-privilege bucket policies.
- Permit access through the approved CloudFront Origin Access Control.
- Support versioned artifact paths.
- Use lifecycle controls for obsolete artifacts.
- Record ownership and deployment evidence.
- Remain separate from production storage.

## Frontend Authentication Boundary

The frontend is not an authorization boundary.

Authentication and authorization must be enforced by the backend identity
and API services.

The frontend may:

- Present login and registration interfaces.
- Initiate approved OIDC flows.
- Initiate passkey or WebAuthn flows.
- Store approved non-sensitive client state.
- Send authenticated requests to approved APIs.

The frontend must not:

- Trust client-side authorization decisions.
- Embed long-term credentials.
- Expose private API responses through public caching.
- Store secrets in browser-accessible configuration.
- Bypass backend tenant or workspace authorization.

## Dynamic Frontend Rendering

Server-side rendering or dynamic frontend execution is not required by the
default design.

If dynamic rendering becomes necessary, it must use:

- Private AWS compute.
- An approved container or serverless runtime.
- Private application subnets.
- Approved security groups.
- HTTPS from CloudFront to the origin.
- WAF protection.
- Origin protection.
- Environment-specific deployment artifacts.

Dynamic frontend compute must not be deployed directly to public subnets
unless a separate approved exception exists.

## Availability

The default static frontend model benefits from:

- CloudFront edge distribution.
- Multi-location edge delivery.
- Private S3 origin.
- Versioned artifact rollback.
- Regional S3 origin placement in eu-west-1.
- Future disaster-recovery design in us-east-1.

Disaster recovery and multi-region frontend origin failover remain deferred.

## Deployment Requirements

Frontend deployment must include:

1. Build the frontend artifact.
2. Run validation and security checks.
3. Generate artifact checksums.
4. Store the artifact in the development S3 bucket.
5. Apply approved metadata and cache headers.
6. Publish through CloudFront.
7. Verify public delivery.
8. Verify authentication and API connectivity.
9. Record deployment evidence.
10. Retain a verified rollback version.

## Environment Isolation

Development frontend assets, buckets, distributions, certificates,
WAF policies and deployment permissions must remain separate from:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.
- Disaster recovery in us-east-1.
- Future expansion in af-south-1.

A development frontend deployment must never publish to a production
distribution or bucket.

## Monitoring

The implementation must monitor:

- CloudFront requests.
- CloudFront error rates.
- Cache-hit ratio.
- S3 origin errors.
- Frontend asset availability.
- JavaScript load failures.
- Authentication redirect failures.
- API connectivity failures.
- Deployment failures.
- Unexpected public asset access.
- Distribution cost.

## Terraform Boundary

- No S3 bucket is created.
- No S3 bucket policy is created.
- No CloudFront distribution is created.
- No Origin Access Control is created.
- No frontend compute service is deployed.
- No certificate is created.
- No Route 53 record is created.
- No WAF association is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No S3 bucket, frontend artifact, CloudFront distribution, dynamic
frontend service, certificate, DNS record or other frontend compute
resource was created by this document.