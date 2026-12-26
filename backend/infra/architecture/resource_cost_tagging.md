# LinkCraftor Resource Cost Tagging Architecture

## Phase

19.1.2 — Resource Cost Tagging

## Status

DESIGN BASELINE — Not deployed

## Environment Binding

- Provider: AWS
- Development account: 569539927870
- Primary region: eu-west-1
- Disaster recovery region: us-east-1, deferred
- Future expansion region: af-south-1, deferred

## Purpose

Resource cost tagging provides consistent metadata for identifying,
allocating and governing LinkCraftor cloud expenditure.

Every taggable resource must receive approved ownership and lifecycle
metadata before deployment.

## Required Tags

The standard LinkCraftor resource tag set is:

- `Project`
- `Product`
- `Environment`
- `RegionRole`
- `Service`
- `Component`
- `Workload`
- `Owner`
- `CostCenter`
- `ManagedBy`
- `Lifecycle`
- `DataClassification`

## Tag Definitions

### `Project`

Identifies the project:

- `LinkCraftor`

### `Product`

Identifies the product or platform:

- `LinkCraftor`
- `LinkCraftor-Platform`
- Approved future product identifier

### `Environment`

Approved values include:

- `DEVELOPMENT`
- `TESTING`
- `STAGING`
- `PRODUCTION`
- `SHARED-SERVICES`
- `SANDBOX`
- `SIMULATION-LAB`

### `RegionRole`

Approved values include:

- `PRIMARY`
- `DISASTER-RECOVERY`
- `FUTURE-EXPANSION`
- `GLOBAL`
- `REGIONAL`

### `Service`

Identifies the AWS or LinkCraftor service category, such as:

- `NETWORKING`
- `COMPUTE`
- `CONTAINERS`
- `STORAGE`
- `DATABASE`
- `SECURITY`
- `OBSERVABILITY`
- `ARTIFACTS`
- `EDGE`
- `DEPLOYMENT`
- `BACKUP`
- `MESSAGING`

### `Component`

Identifies the specific infrastructure component, such as:

- `VPC`
- `SUBNET`
- `ECS-SERVICE`
- `S3-BUCKET`
- `DATABASE`
- `CLOUDWATCH`
- `CLOUDFRONT`
- `ECR`
- `LOAD-BALANCER`

### `Workload`

Identifies the consuming workload, such as:

- `FRONTEND`
- `API`
- `UNIVERSAL-RUNTIME`
- `WORKER`
- `UPLOAD-PROCESSING`
- `DOCUMENT-PROCESSING`
- `SEMANTIC-PROCESSING`
- `SCHEDULED-PROCESSING`
- `CONTROL-PLANE`

### `Owner`

Identifies the responsible team or operational owner.

Owner values must be controlled and must not contain personal secrets
or unrestricted free-form data.

### `CostCenter`

Identifies the approved internal cost center for financial reporting.

### `ManagedBy`

Approved values include:

- `TERRAFORM`
- `AWS-SERVICE`
- `APPROVED-MANUAL`
- `MIGRATION`

Unmanaged production resources are not accepted.

### `Lifecycle`

Approved values include:

- `DESIGN`
- `DEVELOPMENT`
- `TESTING`
- `STAGING`
- `PRODUCTION`
- `DEPRECATED`
- `DECOMMISSIONED`

### `DataClassification`

Approved values include:

- `PUBLIC`
- `INTERNAL`
- `CONFIDENTIAL`
- `RESTRICTED`

Tags must not contain secrets, credentials, access tokens, customer
content or sensitive personal information.

## Tagging Requirements

Resources must be tagged:

- At creation.
- Before environment promotion.
- Before production activation.
- During ownership transfer.
- During major architecture changes.
- Before decommissioning.
- After recovery or replacement.

## Untagged Resource Handling

Untagged or incorrectly tagged resources must:

1. Be detected.
2. Be reported to the responsible owner.
3. Receive a remediation deadline.
4. Be corrected through approved infrastructure changes.
5. Be excluded from production promotion if ownership is unknown.
6. Be reviewed for unauthorized creation.

## Tag Validation

Tag validation must check:

- Required tags are present.
- Values are from approved vocabularies.
- Environment and account alignment is correct.
- Region role is correct.
- Ownership is assigned.
- Cost center is valid.
- Lifecycle status is accurate.
- No forbidden sensitive data is present.

## Environment Isolation

Development tags must not be reused for production resources.

Production resources must not be classified as:

- `DEVELOPMENT`
- `TESTING`
- `SANDBOX`
- `SIMULATION-LAB`

Shared services must use explicit shared-services classification and must
not be silently attributed to production.

## Terraform Integration

Terraform-managed resources should receive tags through:

- Standard provider-level default tags where appropriate.
- Module-level required tags.
- Environment-specific values.
- Validation rules.
- Plan-time checks.
- Reviewed exceptions only where AWS does not support tagging.

## Governance

Tag standards require:

- A documented owner.
- A controlled vocabulary.
- Periodic review.
- Change approval.
- Exception tracking.
- Cost allocation verification.
- Resource inventory integration.

## Terraform Boundary

- No AWS tags are created.
- No tag policy is created.
- No resource is modified.
- No cost category is created.
- No billing configuration is changed.
- No Terraform resource is added.
- Terraform apply is not authorized.

## Deployment Status

This document defines resource cost-tagging standards only.

No AWS resource, tag policy, cost category, billing configuration or
Terraform resource was created or modified.