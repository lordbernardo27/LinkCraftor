# LinkCraftor Web Application Firewall Integration

## Phase
7.1.6 — Web Application Firewall Integration

## Status
DESIGN BASELINE — Not deployed

## Selected AWS Services

- Provider: AWS
- Web Application Firewall: AWS WAF
- Edge integration: Amazon CloudFront
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1
- CloudFront certificate and WAF scope region: us-east-1
- Domain: linkcraftor.com

## Purpose

AWS WAF protects LinkCraftor's public HTTP and HTTPS edge services from
common web attacks and abusive request patterns.

AWS WAF is an application-layer control. It complements:

- AWS Network Firewall.
- Security groups.
- Network ACLs.
- CloudFront.
- TLS termination.
- Application authentication.
- Application authorization.
- DDoS protection.

AWS WAF does not replace identity or application security controls.

## Association Target

The primary target is the approved CloudFront distribution.

Potential later associations may include:

- Regional Application Load Balancers.
- API Gateway endpoints.
- Other approved AWS web entry points.

WAF associations must remain environment-specific.

## Baseline Protection

The final web ACL should evaluate:

- HTTP method.
- URI path.
- Query parameters.
- Headers.
- Cookies where required.
- Source IP and geographic signals where approved.
- Request size.
- Rate behavior.
- Known malicious patterns.
- Managed rule-group findings.

## Managed Rules

The implementation should evaluate AWS-managed rule groups for:

- Common web exploits.
- Known malicious request patterns.
- SQL injection.
- Cross-site scripting.
- Path traversal.
- Protocol anomalies.
- Bot or abuse patterns where appropriate.

Managed rules require:

- Version and update monitoring.
- False-positive review.
- Scope restrictions.
- Exclusion documentation.
- Testing before production enforcement.

## Custom Rules

Custom rules may be required for:

- LinkCraftor-specific abuse patterns.
- Authentication endpoint protection.
- Upload endpoint restrictions.
- API request-size limits.
- Webhook signature enforcement support.
- Administrative endpoint restrictions.
- Workspace or tenant request boundaries.
- Known malicious IP or ASN blocking.

Custom rules must have:

- A documented purpose.
- An owner.
- A priority.
- A monitoring action.
- A rollback plan.
- An expiry or review date.

## Default Action

The web ACL must use a controlled default action.

Potential actions:

- Allow.
- Block.
- Count.
- CAPTCHA or challenge where appropriate.

New rules should initially use monitoring or count mode when false
positives could disrupt legitimate customers. Enforcement requires
reviewed evidence.

## Authentication Endpoint Protection

Authentication endpoints, including approved `auth.linkcraftor.com`
paths, require special controls.

Potential protections include:

- Rate-based rules.
- Login abuse detection.
- Credential-stuffing indicators.
- Request-size controls.
- Bot and automation controls.
- IP reputation signals.
- Safe challenge behavior.

WAF must not interfere with legitimate OIDC, passkey or WebAuthn flows.

## Upload Endpoint Protection

Upload endpoints require controls for:

- Maximum request size.
- Allowed HTTP methods.
- Content-type validation support.
- Rate limits.
- Authentication requirements.
- Abuse detection.
- Oversized or malformed request handling.

WAF does not replace server-side file validation, malware scanning,
content inspection or authorization.

## API Protection

Public API endpoints require:

- Method restrictions.
- Rate-based controls.
- Authentication enforcement at the application layer.
- Request-size limits.
- Safe error responses.
- Monitoring of blocked and challenged traffic.
- Separation of public and private API paths.

WAF must not cache or expose private API responses.

## Logging and Monitoring

The implementation must record:

- Allowed requests where required.
- Blocked requests.
- Counted requests.
- Challenged requests.
- Matched rule.
- Rule-group source.
- Request path.
- Source metadata.
- Timestamp.
- Associated distribution or resource.

WAF logs must be integrated with the approved observability
architecture.

## False-Positive Management

A WAF rule must not be disabled broadly to resolve an isolated false
positive.

The process must be:

1. Identify the exact rule.
2. Identify the exact request pattern.
3. Confirm the request is legitimate.
4. Create the narrowest exclusion.
5. Record the owner and reason.
6. Test the exclusion.
7. Monitor the result.

## Environment Isolation

Development WAF web ACLs and rule groups must remain separate from:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.
- Disaster recovery in us-east-1.
- Future expansion in af-south-1.

Development WAF rules must not be attached to production distributions.

## Cost and Operational Controls

The implementation must monitor:

- Request volume.
- WAF request charges.
- Managed-rule processing.
- Challenge and CAPTCHA usage.
- Block rates.
- False positives.
- Rule complexity.
- Web ACL changes.

## Terraform Boundary

- No AWS WAF web ACL is created.
- No WAF rule group is created.
- No managed rule group is attached.
- No CloudFront association is created.
- No WAF logging configuration is created.
- No rate-based rule is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No AWS WAF web ACL, rule group, rule, CloudFront association,
logging configuration or other WAF resource was created by this
document.