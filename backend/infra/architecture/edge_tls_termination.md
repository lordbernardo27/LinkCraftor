# LinkCraftor Edge TLS Termination Architecture

## Phase
7.1.5 — Edge TLS Termination

## Status
DESIGN BASELINE — Not deployed

## Environment

- Provider: AWS
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary application region: eu-west-1
- CloudFront certificate region: us-east-1
- Domain: linkcraftor.com
- Known authentication hostname: auth.linkcraftor.com

## Purpose

TLS termination provides encrypted HTTPS connections between clients and
LinkCraftor's approved public edge services.

TLS must protect:

- Public application access.
- Authentication services.
- Public API access.
- Documentation.
- Static assets.
- Approved webhook endpoints.
- Other authorized public services.

## Certificate Services

### CloudFront Certificates

Certificates used by Amazon CloudFront must be issued or imported in:

- us-east-1

CloudFront certificate requirements include:

- Approved domain names.
- Valid certificate status.
- Automatic renewal where supported.
- Restricted certificate-management access.
- Certificate transparency and ownership review.
- Environment-specific certificate separation.

### Regional Origin Certificates

Certificates used by regional AWS origins, such as an Application Load
Balancer in eu-west-1, must be managed in:

- eu-west-1

CloudFront and regional-origin certificates are separate resources and
must not be assumed to be interchangeable.

## Domain Coverage

Potential certificate names may include:

- linkcraftor.com
- auth.linkcraftor.com
- Approved public subdomains

Wildcard certificates require separate approval and must not be used
where narrower names provide better isolation.

No certificate name is issued or modified by this document.

## TLS Policy

The final edge policy must:

- Redirect HTTP to HTTPS where HTTP is temporarily required.
- Use an approved modern TLS security policy.
- Disable obsolete protocols.
- Use approved cipher suites.
- Reject invalid or expired certificates.
- Support certificate rotation without service interruption.
- Preserve secure headers and origin authorization.

## Client-to-Edge Encryption

The client connection terminates at the approved public edge, such as
CloudFront or another authorized load-balancing layer.

The edge must:

- Present the correct certificate.
- Validate the requested hostname.
- Use SNI-compatible certificate selection.
- Return controlled errors for unknown hostnames.
- Prevent certificate mismatch behavior.

## Edge-to-Origin Encryption

CloudFront-to-origin traffic must use HTTPS for:

- Application origins.
- Authentication origins.
- API origins.
- Other sensitive origins.

Origin certificates must be validated according to the approved edge
and origin architecture.

TLS between the edge and origin does not replace:

- Security groups.
- AWS Network Firewall.
- Application authentication.
- Origin authorization.
- WAF controls.

## Authentication and Session Protection

TLS termination must support secure handling of:

- Authentication cookies.
- Secure and HttpOnly cookie attributes.
- SameSite policy.
- Authorization headers.
- OIDC redirects.
- Passkey and WebAuthn origins.
- Token exchange endpoints.

Private or identity-specific responses must not be cached merely because
TLS has terminated at the edge.

## Certificate Lifecycle

Every certificate must have:

- An owner.
- Covered domain names.
- Issuing authority.
- Region.
- Renewal method.
- Expiry monitoring.
- Replacement procedure.
- Emergency rollback procedure.
- Access audit evidence.

Certificate renewal failure must create an operational alert before
service interruption.

## Environment Isolation

Development certificates must remain separate from:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.
- Disaster recovery in us-east-1.
- Future expansion in af-south-1.

Development certificates must not be attached to production
distributions or load balancers.

## DNS Relationship

Public DNS records must point to the approved CloudFront distribution
or public edge endpoint.

Private DNS names, including:

internal.dev.linkcraftor.com

must never be included in public certificates or public DNS records.

## Certificate Security

Certificate-management permissions must be limited to authorized
infrastructure and security identities.

Private keys must:

- Remain managed by AWS certificate services or approved secure import
  controls.
- Never be committed to the repository.
- Never be placed in application configuration.
- Never be exposed to workloads unnecessarily.
- Be rotated or replaced through a controlled process.

## TLS Monitoring

The implementation must monitor:

- Certificate expiry.
- Renewal status.
- Invalid certificate errors.
- TLS handshake failures.
- HTTP-to-HTTPS redirect behavior.
- Unexpected hostname requests.
- Origin TLS failures.
- Distribution and load-balancer certificate associations.

## Terraform Boundary

- No ACM certificate is requested.
- No certificate is imported.
- No CloudFront certificate association is created.
- No load-balancer certificate listener is created.
- No DNS record is created.
- No TLS policy is applied.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No certificate, certificate validation record, CloudFront TLS
association, load-balancer certificate listener or TLS configuration was
created by this document.