# LinkCraftor Static Asset Delivery Architecture

## Phase
7.1.3 — Static Asset Delivery

## Status
DESIGN BASELINE — Not deployed

## Selected AWS Services

- Object storage: Amazon S3
- Delivery network: Amazon CloudFront
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1
- Domain: linkcraftor.com

## Purpose

Static assets are stored privately in Amazon S3 and delivered through
Amazon CloudFront.

Potential static assets include:

- Frontend JavaScript.
- CSS files.
- Images.
- Fonts.
- Public documentation assets.
- Versioned public downloads.
- Other approved immutable files.

## Storage Security

The S3 origin must:

- Remain private.
- Block public bucket access.
- Deny public object access.
- Use least-privilege bucket policies.
- Use encryption at rest.
- Use access logging or equivalent audit evidence.
- Use lifecycle policies where appropriate.
- Separate development, staging and production buckets.

## CloudFront Origin Access

CloudFront must access the S3 origin using Origin Access Control where
supported.

The S3 bucket policy must:

- Permit access only to the approved CloudFront distribution.
- Deny unauthorized principals.
- Prevent direct public access.
- Restrict access to the intended environment.
- Be managed through reviewed infrastructure code.

## Asset Naming

Assets should use deterministic, version-aware paths.

Examples:

- `/assets/app/<version>/app.js`
- `/assets/app/<version>/app.css`
- `/assets/images/<version>/logo.svg`
- `/docs/<version>/index.html`

Immutable, versioned assets are preferred because they reduce the need
for emergency cache invalidation.

## Asset Classification

### Public Static Assets

May include:

- Public frontend resources.
- Public documentation.
- Public images.
- Public fonts.
- Public versioned downloads.

### Private Assets

Must not be delivered through an unrestricted public distribution:

- Workspace-specific files.
- Customer uploads.
- Private documents.
- Billing records.
- Internal reports.
- Secrets.
- Tenant-specific exports.

Private assets require authenticated application access and a separate
authorized delivery mechanism.

## Content-Type and Security Headers

Static delivery must define:

- Correct content types.
- Content encoding.
- Cache-Control headers.
- Content-Security-Policy requirements.
- X-Content-Type-Options.
- Referrer-Policy.
- Permissions-Policy where applicable.

Security headers must not be configured in a way that breaks approved
application functionality.

## Versioning and Integrity

The implementation should support:

- Asset version identifiers.
- Immutable object naming.
- S3 versioning where appropriate.
- Build-artifact checksums.
- Integrity verification.
- Controlled promotion between environments.
- Rollback to a previously verified asset version.

## Deployment Flow

The target flow is:

1. Build approved frontend or documentation assets.
2. Validate the asset package.
3. Generate checksums.
4. Upload to the environment-specific private S3 bucket.
5. Apply approved metadata and cache headers.
6. Publish through the approved CloudFront distribution.
7. Verify delivery.
8. Record deployment evidence.

## Access and Ownership

Every static-asset bucket and distribution must have:

- Environment ownership.
- Product or service ownership.
- Deployment ownership.
- Access review.
- Cost allocation tags.
- Recovery and retention requirements.

## Regional Architecture

The primary region is:

- eu-west-1

Disaster recovery in us-east-1 and future expansion in af-south-1
remain deferred.

CloudFront is globally distributed, but S3 origins must follow the
approved regional and environment architecture.

## Cost Controls

The implementation must monitor:

- S3 storage.
- S3 requests.
- CloudFront requests.
- CloudFront data transfer.
- Cache hit ratio.
- Invalidations.
- Unused or obsolete asset versions.

Version retention and lifecycle policies must prevent uncontrolled
storage growth.

## Terraform Boundary

- No S3 bucket is created.
- No bucket policy is created.
- No CloudFront origin is configured.
- No CloudFront distribution is created.
- No asset is uploaded.
- No public DNS record is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No S3 bucket, object, bucket policy, CloudFront origin, CloudFront
distribution or static asset was created by this document.