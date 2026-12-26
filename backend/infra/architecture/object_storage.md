# LinkCraftor Object Storage Architecture

## Phase

10.1.1 — Object Storage

## Status

DESIGN BASELINE — Not deployed

## Selected AWS Service

- Amazon S3
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1

## Purpose

Amazon S3 provides durable object storage for LinkCraftor documents,
website content, frontend assets, exports, processing results and
approved application artifacts.

## Requirements

Object storage must:

- Remain private.
- Block public access.
- Use encryption at rest.
- Use versioning where required.
- Use least-privilege bucket policies.
- Use environment-specific buckets or prefixes.
- Record object ownership and provenance.
- Support lifecycle management.
- Support recovery and retention requirements.

## Data Separation

Storage must separate:

- Customer uploads.
- Website acquisition content.
- Universal runtime data.
- Processing outputs.
- Frontend assets.
- Reports and exports.
- Backups.
- Temporary objects.
- Archived objects.

## Access

Access must use:

- IAM roles.
- Task identities.
- Approved VPC endpoints.
- Explicit bucket policies.
- Audited application access.

Public access is not authorized by default.

## Terraform Boundary

- No S3 bucket is created.
- No bucket policy is created.
- No object is uploaded.
- No lifecycle rule is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No bucket, object, policy or storage resource was created by this document.