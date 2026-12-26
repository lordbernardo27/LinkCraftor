# LinkCraftor Managed Service Maintenance Architecture

## Phase

18.1.6 — Managed Service Maintenance

## Status

DESIGN BASELINE — Not deployed

## Purpose

Managed-service maintenance tracks AWS service updates, maintenance
windows, compatibility, deprecation and operational impact.

## Services

Maintenance planning applies to:

- ECS and Fargate.
- Aurora and managed databases.
- S3.
- EFS.
- CloudFront.
- Route 53.
- WAF.
- CloudWatch.
- Secrets Manager.
- KMS.
- Backup.
- CodePipeline and CodeBuild.

## Requirements

Every managed service must have:

- An owner.
- Supported-version awareness.
- Maintenance window.
- Compatibility review.
- Backup or rollback plan.
- Communication procedure.
- Post-maintenance validation.

## Restrictions

Managed-service changes must not be accepted blindly. They require
impact review for security, compatibility, performance and cost.

## Terraform Boundary

- No maintenance window is created.
- No managed service is changed.
- No version is upgraded.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No managed-service maintenance, update or AWS resource change was
performed by this document.