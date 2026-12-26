# LinkCraftor Database Network Isolation Architecture

## Phase

11.1.5 — Database Network Isolation

## Status

DESIGN BASELINE — Not deployed

## Network Placement

All database infrastructure must use the private data subnets:

- 10.10.112.0/20 in eu-west-1a.
- 10.10.128.0/20 in eu-west-1b.
- 10.10.144.0/20 in eu-west-1c.

## Prohibited Access

Databases must not allow:

- Public Internet access.
- Public IP assignment.
- Direct access from public edge components.
- Direct access from frontend assets.
- Broad unrestricted VPC access.
- Cross-environment access.
- Unapproved administrative access.

## Approved Access

Database access must be limited to:

- Approved backend API security groups.
- Approved runtime security groups.
- Approved worker security groups.
- Approved backup and operational identities.
- Explicit ports and protocols.

## Identity Boundary

Network access does not replace:

- Database authentication.
- Tenant authorization.
- Workspace authorization.
- IAM authorization.
- Application authorization.
- Audit controls.

## Environment Isolation

Development databases must remain separate from:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.
- Disaster recovery in us-east-1.
- Future expansion in af-south-1.

## Terraform Boundary

- No database subnet group is created.
- No security group is created.
- No route is changed.
- No database is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No database network, subnet group, route, security group or database
resource was created by this document.