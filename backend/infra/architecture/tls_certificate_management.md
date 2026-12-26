# LinkCraftor TLS Certificate Management Architecture

## Phase

12.1.7 — TLS Certificate Management

## Selected AWS Service

- AWS Certificate Manager
- CloudFront certificate region: us-east-1
- Regional origin certificate region: eu-west-1
- Environment: DEVELOPMENT

## Status

DESIGN BASELINE — Not deployed

## Purpose

AWS Certificate Manager manages certificates required for secure public
and internal TLS connections.

## Certificate Classes

Certificates may cover:

- CloudFront public domains.
- Regional load-balancer origins.
- API endpoints.
- Authentication endpoints.
- Approved internal services where required.

Private DNS names must not be placed in public certificates.

## Requirements

Certificates must:

- Use approved domain names.
- Be environment-specific.
- Use modern TLS policies.
- Support renewal.
- Have monitored expiry.
- Have documented ownership.
- Be restricted to authorized associations.
- Never expose private keys unnecessarily.

## Regional Rules

CloudFront certificates must be managed in us-east-1.

Regional origin certificates must be managed in the region where the
origin operates, including eu-west-1.

## Terraform Boundary

- No ACM certificate is requested.
- No certificate is imported.
- No validation record is created.
- No listener association is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No certificate, validation record, association or TLS resource was created
by this document.