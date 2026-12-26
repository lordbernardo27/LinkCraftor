# LinkCraftor Cloud Cost Allocation Architecture

## Phase

19.1.1 — Cloud Cost Allocation

## Status

DESIGN BASELINE — Not deployed

## Environment Binding

- Provider: AWS
- Development account: 569539927870
- Primary region: eu-west-1
- Disaster recovery region: us-east-1, deferred
- Future expansion region: af-south-1, deferred

## Purpose

Cloud cost allocation provides accurate ownership and usage attribution
for LinkCraftor infrastructure.

Cost allocation must identify where spending originates and which
environment, service, workload or business capability is responsible.

## Allocation Dimensions

Costs should be attributable by:

- AWS account.
- Environment.
- Region.
- Availability Zone where applicable.
- AWS service.
- Resource type.
- Application component.
- Infrastructure phase.
- Product or platform capability.
- Workspace or tenant where measurable.
- Pipeline or workload category.
- Cost center.
- Service owner.
- Lifecycle status.
- Development, testing, staging or production classification.

## Environment Allocation

The following environments must remain separately attributable:

- DEVELOPMENT.
- TESTING.
- STAGING.
- PRODUCTION.
- SHARED SERVICES.
- SANDBOX.
- SIMULATION LAB.

Development costs must not be combined with production costs in reporting.

## Regional Allocation

Regional reporting must distinguish:

- eu-west-1 — primary region.
- us-east-1 — disaster recovery region, deferred.
- af-south-1 — future expansion region, deferred.

Cross-region costs must identify both the source and destination region
where applicable.

## Service Allocation

Cost reporting should distinguish major AWS service groups, including:

- Networking.
- Compute.
- Containers.
- Storage.
- Databases.
- Security.
- Observability.
- Artifact registries.
- Edge and content delivery.
- Deployment infrastructure.
- Backup and recovery.
- Messaging and processing services.

## Workload Allocation

Where supported, costs should be attributable to:

- Frontend delivery.
- Backend APIs.
- Universal runtime services.
- Worker services.
- Background processing.
- Scheduled processing.
- Upload processing.
- Website acquisition.
- Document processing.
- Semantic processing.
- Search and indexing.
- Control-plane services.

## Tagging and Metadata

The implementation should use consistent AWS resource metadata.

Required tag categories include:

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

Tags must use controlled values and must not contain secrets,
credentials or sensitive customer data.

## Shared Cost Treatment

Shared infrastructure costs must be allocated using documented rules.

Potential allocation methods include:

- Direct ownership.
- Proportional resource usage.
- Request volume.
- Compute time.
- Storage consumption.
- Data transfer.
- Queue or job volume.
- Workspace usage.
- Equal distribution only where no better measurement exists.

Shared services must not be silently assigned to production.

## Unallocated Costs

Unallocated or untagged costs must be reported separately.

The implementation must:

- Detect untagged resources.
- Identify missing cost metadata.
- Assign an owner for correction.
- Track remediation.
- Prevent unallocated costs from becoming permanent.
- Report allocation coverage over time.

## Cost and Usage Data

The future implementation may use:

- AWS Cost Explorer.
- AWS Cost and Usage Report.
- AWS cost allocation tags.
- AWS cost categories.
- Account-level billing data.
- Resource metadata.
- Application usage metrics.
- Workspace and workload usage records.

Cost and usage data must be protected according to its sensitivity.

## LinkCraftor Usage Attribution

Where technically measurable, infrastructure costs should eventually
support attribution to:

- Workspace.
- Tenant.
- Customer.
- Batch upload.
- Document-processing job.
- Pipeline execution.
- API usage.
- Plugin workload.
- Action Unit consumption.

Usage attribution must not expose one customer's data to another customer.

## Governance

Every cost allocation rule must have:

- A documented purpose.
- An owner.
- A source of truth.
- A review date.
- A defined correction process.
- A clear treatment for missing data.
- Environment isolation.

## Terraform Boundary

- No AWS cost allocation tag is created.
- No Cost Category is created.
- No Cost and Usage Report is created.
- No budget is created.
- No billing configuration is changed.
- No AWS resource is modified.
- No Terraform resource is added.
- Terraform apply is not authorized.

## Deployment Status

This document creates the cloud cost allocation design baseline only.

No AWS billing configuration, cost allocation tag, cost category,
Cost and Usage Report or Terraform resource was created.