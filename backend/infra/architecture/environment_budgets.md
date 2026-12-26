# LinkCraftor Environment Budgets Architecture

## Phase

19.1.3 — Environment Budgets

## Status

DESIGN BASELINE — Not deployed

## Environment Binding

- Provider: AWS
- Development account: 569539927870
- Primary region: eu-west-1
- Disaster recovery region: us-east-1, deferred
- Future expansion region: af-south-1, deferred

## Purpose

Environment budgets define spending boundaries for each LinkCraftor
environment and provide early visibility when expenditure exceeds the
approved financial plan.

Budgets are financial control mechanisms. They do not automatically
authorize service shutdown unless a separate approved automation exists.

## Budget Scope

Budgets should be defined separately for:

- DEVELOPMENT.
- TESTING.
- STAGING.
- PRODUCTION.
- SHARED SERVICES.
- SANDBOX.
- SIMULATION LAB.
- Disaster recovery infrastructure when deployed.
- Future regional infrastructure when deployed.

Development and production spending must never be combined into one
undifferentiated budget.

## Budget Dimensions

Budgets may be scoped by:

- AWS account.
- Environment.
- Region.
- AWS service.
- Cost allocation tags.
- Cost categories.
- Cost center.
- Workload.
- Owner.
- Product capability.
- Billing period.
- Actual cost.
- Forecasted cost.

## Budget Types

The design supports:

### Monthly Cost Budgets

Used to monitor recurring monthly expenditure.

### Quarterly Cost Budgets

Used for broader infrastructure planning and financial review.

### Annual Cost Budgets

Used for yearly operating-plan control.

### Service-Specific Budgets

Used for high-risk or high-growth services such as:

- Compute.
- Database.
- Storage.
- Data transfer.
- NAT Gateway.
- CloudFront.
- Observability.
- Artifact storage.
- Messaging.
- Backup.

### Workload Budgets

Used for workload categories such as:

- Upload processing.
- Document processing.
- Universal runtime.
- Worker fleet.
- API traffic.
- Semantic processing.
- Batch workloads.

## Budget Thresholds

Each budget should define thresholds for:

- Early warning.
- Review required.
- Forecast breach.
- Actual breach.
- Critical escalation.

Threshold values must be approved from the LinkCraftor financial baseline.
No arbitrary production threshold is created by this document.

## Actual and Forecast Monitoring

Budget monitoring must distinguish between:

- Actual expenditure already incurred.
- Forecast expenditure for the budget period.
- One-time infrastructure expenditure.
- Recurring service expenditure.
- Unexpected or anomalous expenditure.
- Shared-service expenditure.
- Deferred or committed expenditure.

Forecast breaches must be reported before the actual budget is exceeded
where the forecast is sufficiently reliable.

## Environment Controls

### Development

Development budgets must identify:

- Experimental workloads.
- Temporary resources.
- Test data.
- Development compute.
- Non-production traffic.

Development resources must be reviewed for unnecessary persistence.

### Testing

Testing budgets must account for:

- Automated test execution.
- Temporary environments.
- Load testing.
- Test databases.
- Test storage and logs.

### Staging

Staging budgets must account for production-like capacity while remaining
separately attributable.

### Production

Production budgets require:

- Stronger alerting.
- Owner escalation.
- Forecast review.
- Service-impact assessment before corrective action.
- No automatic shutdown without explicit authorization.

### Shared Services

Shared-services costs must use documented allocation rules and must not
be silently assigned to production.

## Budget Notifications

Notifications should be routed to approved operational and financial
recipients.

Notification events include:

- Threshold reached.
- Forecast breach.
- Actual breach.
- Unexpected service growth.
- Missing cost allocation.
- Budget configuration change.
- Repeated threshold breach.

## Budget Governance

Every budget must have:

- An owner.
- An environment.
- A cost center.
- A defined period.
- A documented scope.
- Threshold rationale.
- Notification recipients.
- Review frequency.
- Change history.
- Escalation procedure.

## Budget Review

Budget reviews must evaluate:

- Actual versus planned cost.
- Forecast accuracy.
- Cost growth.
- Unallocated expenditure.
- Idle resources.
- Workload cost trends.
- Cost per job or workspace where available.
- Corrective actions.
- Required budget revision.

## Safety Boundary

Budgets must not automatically:

- Delete infrastructure.
- Stop production workloads.
- Revoke customer access.
- Disable data processing.
- Remove backups.
- Modify IAM permissions.

Any automated response requires a separate approved design and safety
review.

## Terraform Boundary

- No AWS Budget is created.
- No budget notification is created.
- No SNS topic is created.
- No billing configuration is changed.
- No cost category is created.
- No AWS resource is modified.
- No Terraform resource is added.
- Terraform apply is not authorized.

## Deployment Status

This document defines the environment-budget design only.

No AWS Budget, notification, billing rule, cost category or Terraform
resource was created or modified.