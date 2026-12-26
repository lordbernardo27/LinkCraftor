# LinkCraftor Infrastructure Logs Architecture

## Phase

17.1.2 — Infrastructure Logs

## Status

DESIGN BASELINE — Not deployed

## Selected AWS Services

- Amazon CloudWatch Logs.
- Amazon ECS logging.
- AWS service logging where approved.

## Purpose

Infrastructure logs provide evidence for troubleshooting, security review,
deployment validation, recovery and operational investigation.

## Log Sources

Potential sources include:

- ECS containers.
- Load balancers.
- CloudFront.
- AWS WAF.
- Route 53.
- Databases.
- VPC Flow Logs.
- AWS Backup.
- CodePipeline and CodeBuild.
- CloudTrail.
- Application services.

## Requirements

Logs must include:

- Timestamp.
- Environment.
- Service.
- Resource.
- Severity.
- Correlation identifier.
- Request or job identifier where authorized.
- Structured event details.

## Protection

Logs must not contain:

- Passwords.
- Secret values.
- Private keys.
- Session tokens.
- Unnecessary customer data.
- Unredacted sensitive payloads.

## Terraform Boundary

- No log group is created.
- No logging configuration is applied.
- No subscription filter is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No log group, log stream, subscription or logging resource was created by
this document.