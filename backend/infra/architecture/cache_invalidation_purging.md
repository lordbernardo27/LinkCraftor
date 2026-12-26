# LinkCraftor Cache Invalidation and Purging Architecture

## Phase

7.1.9 — Cache Invalidation and Purging

## Status

DESIGN BASELINE — Not deployed

## Environment

- Provider: AWS
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary application region: eu-west-1
- Edge service: Amazon CloudFront
- Domain: linkcraftor.com

## Purpose

Cache invalidation removes previously cached CloudFront objects when
versioned publication, emergency correction or security remediation
requires immediate edge refresh.

Invalidation must be controlled because it creates operational activity
and may incur CloudFront charges.

## Preferred Publication Strategy

Versioned asset paths are the preferred cache-refresh mechanism.

Examples:

- `/assets/app/v1.0.0/app.js`
- `/assets/app/v1.0.1/app.js`
- `/docs/v2026-12-25/index.html`

The preferred deployment flow is:

1. Publish a new versioned asset.
2. Verify the asset at the origin.
3. Verify CloudFront delivery.
4. Update the application reference.
5. Retain the previous verified version for rollback.
6. Invalidate only when necessary.

Routine deployments must not depend on broad invalidation.

## Cacheable Content

Potentially cacheable content includes:

- Versioned JavaScript.
- Versioned CSS.
- Images.
- Fonts.
- Public documentation.
- Immutable public downloads.
- Public static resources.

These assets should use deterministic names and long cache lifetimes.

## Content That Must Not Be Purged Through Public Broad Paths

The following must not be exposed through unrestricted public cache
purging workflows:

- Authenticated responses.
- Workspace-specific content.
- Customer uploads.
- Private documents.
- Billing information.
- User profiles.
- Job status responses.
- Secrets.
- Tenant-specific API responses.
- Security-sensitive responses.

Private content must use appropriate cache-control behavior and must not
depend on an operator remembering to invalidate it.

## Invalidation Scope

Invalidations must be as narrow as possible.

Preferred examples:

- `/assets/app/v1.0.1/app.js`
- `/docs/v2026-12-25/*`
- `/images/logo.svg`

Broad invalidations such as `/*` require explicit justification and
approval.

Every invalidation request must record:

- Distribution ID.
- Environment.
- Requested paths.
- Requesting identity.
- Business reason.
- Change or incident reference.
- Timestamp.
- Verification result.
- Rollback or follow-up action.

## Emergency Invalidation

Emergency invalidation may be required for:

- Security-sensitive content.
- Incorrect public content.
- Exposed or mispublished assets.
- Malicious or compromised files.
- Incorrect cache behavior.
- Urgent legal or regulatory correction.
- Public service recovery.

Emergency invalidation must:

1. Identify the affected paths.
2. Stop further publication of the affected content.
3. Replace or remove the origin object.
4. Submit the narrowest viable invalidation.
5. Verify the edge response.
6. Confirm that stale content is no longer served.
7. Record the incident and evidence.
8. Rotate or revoke related credentials where applicable.

## Invalidation Verification

After an invalidation, verification must confirm:

- The invalidation completed.
- The intended paths return the new content.
- The old content is no longer served.
- Cache-control headers are correct.
- The origin contains the approved version.
- Unaffected paths remain available.
- Private content is not exposed.
- The CloudFront distribution is healthy.

Verification must be performed from more than one approved network
location when the change is security-sensitive or service-critical.

## Permissions

Cache invalidation permissions must be restricted to authorized
deployment or operations identities.

The implementation must:

- Deny arbitrary user invalidation access.
- Separate development and production permissions.
- Log all invalidation requests.
- Require reviewed deployment automation where possible.
- Prevent unauthorized use of wildcard paths.
- Review invalidation permissions periodically.

## Failed Invalidation

If an invalidation fails:

- Do not assume that cached content has been removed.
- Review the CloudFront response and invalidation status.
- Confirm the distribution and paths.
- Retry only after identifying the cause.
- Use versioned publication for recovery where practical.
- Escalate if stale or unsafe content remains available.

## Cost and Operational Controls

The implementation must monitor:

- Number of invalidation requests.
- Invalidated path count.
- Wildcard usage.
- Invalidation-related charges.
- Repeated invalidation patterns.
- Deployment failures caused by stale content.
- Cache-hit ratio after invalidation.
- Origin request increase after purging.

Frequent invalidation indicates that asset versioning or cache-policy
design requires improvement.

## Environment Isolation

Development invalidations must remain separate from:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.
- Disaster recovery in us-east-1.
- Future expansion in af-south-1.

A development deployment must never invalidate a production distribution.

## Terraform Boundary

- No CloudFront distribution is created.
- No invalidation is issued.
- No cache policy is created.
- No origin request policy is created.
- No S3 object is modified.
- No DNS record is changed.
- No IAM permission is changed.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No CloudFront invalidation, cache policy, distribution, object change,
permission change or other AWS resource was created or modified by this
document.