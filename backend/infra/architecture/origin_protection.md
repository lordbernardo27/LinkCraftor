# LinkCraftor Origin Protection Architecture

## Phase

7.1.8 — Origin Protection

## Status

DESIGN BASELINE — Not deployed

## Environment

- Provider: AWS
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary application region: eu-west-1
- CloudFront scope: global
- Domain: linkcraftor.com

## Purpose

Origin protection prevents users from bypassing LinkCraftor's approved
public edge and connecting directly to application, API or storage origins.

The approved public request path is:

1. Client.
2. Route 53.
3. Amazon CloudFront.
4. AWS WAF.
5. Protected origin.
6. Private LinkCraftor services.

## Origin Types

Potential approved origins include:

- Private Amazon S3 buckets.
- Approved Application Load Balancers.
- Approved API Gateway endpoints.
- Other AWS origins explicitly approved by architecture.

Origins must be environment-specific and must not be shared between
DEVELOPMENT, TESTING, STAGING or PRODUCTION without approval.

## S3 Origin Protection

Static assets must use private Amazon S3 buckets.

Requirements:

- Block public bucket access.
- Deny public object access.
- Use CloudFront Origin Access Control where supported.
- Permit access only to the approved CloudFront distribution.
- Use least-privilege bucket policies.
- Encrypt objects at rest.
- Prevent direct public S3 URLs from serving protected content.
- Maintain separate buckets for each environment.
- Record bucket ownership and access evidence.

CloudFront must be the approved delivery path for public static assets.

## Application Origin Protection

Application and API origins must not be directly exposed as unrestricted
public services.

Where an Application Load Balancer is used:

- Permit traffic only from approved CloudFront origin-facing sources.
- Use the AWS-managed CloudFront origin-facing prefix list where
  appropriate.
- Apply restrictive security-group rules.
- Use HTTPS between CloudFront and the origin.
- Validate the expected hostname.
- Use origin authentication controls where required.
- Keep application targets private.
- Prevent direct access to backend instances.

CloudFront origin access controls must not be treated as a replacement
for application authentication.

## Origin Request Validation

Origins must validate:

- Host header.
- TLS connection.
- HTTP method.
- Request path.
- Required CloudFront headers.
- Authentication context.
- Request size.
- Content type where applicable.
- Tenant or workspace authorization.
- Webhook signatures where applicable.

A custom origin header may support origin verification, but it must not be
the only security control.

## Direct-Origin Access Prevention

The implementation must prevent or restrict:

- Direct load-balancer access.
- Direct instance access.
- Public S3 object access.
- Direct API origin access.
- Origin access using guessed hostnames.
- Origin access using stale DNS records.
- Public access to private service endpoints.
- Access that bypasses AWS WAF where protection is required.

Origin DNS names must not be published as public LinkCraftor service
names.

## CloudFront-to-Origin TLS

CloudFront-to-origin traffic must use HTTPS for:

- Application origins.
- Authentication origins.
- API origins.
- Administrative or sensitive origins.
- Other origins carrying private or authenticated data.

Origin certificates must:

- Match the expected hostname.
- Remain valid and monitored.
- Use an approved TLS policy.
- Support controlled renewal.
- Remain separate by environment.
- Never expose private keys to workloads unnecessarily.

## Authentication and Authorization

Origin protection does not replace:

- User authentication.
- Tenant authorization.
- Workspace authorization.
- API authorization.
- Service identity validation.
- Signed URL or signed-cookie controls where required.
- Application-level access decisions.

Authenticated and private responses must not be publicly cached.

## Private Application Architecture

Backend APIs, workers, universal runtime services and databases remain
private inside the dedicated LinkCraftor VPC.

The public edge may forward only to approved application targets.

The following must not be public origins:

- Worker services.
- Databases.
- Queue consumers.
- Internal orchestration services.
- Internal control-plane services.
- Private service endpoints.
- Management interfaces.

## Origin Health and Failure Behavior

Origin protection must define:

- Health checks.
- Timeout values.
- Retry behavior.
- Failure responses.
- Circuit-breaking behavior where applicable.
- Origin failover rules.
- Alerting for origin failures.
- Safe recovery procedures.

An unhealthy origin must not cause traffic to be routed to an
unauthorized or unverified destination.

## Environment Isolation

Development origins, buckets, load balancers, certificates, policies and
logs must remain separate from:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.
- Disaster recovery in us-east-1.
- Future expansion in af-south-1.

Development CloudFront distributions must not use production origins.

## Monitoring and Verification

The implementation must monitor:

- Direct-origin request attempts.
- Requests reaching the origin.
- CloudFront-to-origin TLS failures.
- Origin authentication failures.
- Unexpected origin hostnames.
- S3 access-denied events.
- Load-balancer access patterns.
- Origin response codes.
- Origin saturation.
- Requests bypassing expected WAF or CloudFront controls.

Origin-access tests must confirm that direct origin access is denied or
restricted as designed.

## Terraform Boundary

- No S3 bucket is created.
- No S3 bucket policy is created.
- No Origin Access Control is created.
- No load balancer is created.
- No origin security group is created.
- No CloudFront distribution is created.
- No origin certificate is created.
- No DNS record is created.
- No origin access rule is applied.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No S3 bucket, bucket policy, CloudFront Origin Access Control, load
balancer, origin security group, certificate, DNS record or other origin
protection resource was created by this document.