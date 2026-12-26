# LinkCraftor Primary Application Database Infrastructure

## Phase

11.1.1 — Primary Application Database Infrastructure

## Status

DESIGN BASELINE — Not deployed

## Selected AWS Service

- Amazon Aurora PostgreSQL-Compatible
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1
- Database tier: Private data subnets

## Purpose

The primary application database stores authoritative transactional state
for LinkCraftor.

Potential data includes:

- Accounts.
- Workspaces.
- Subscriptions.
- Permissions.
- Application settings.
- Link records.
- Job references.
- Audit metadata.
- Product and billing state.

## Network Placement

Database instances must use private data subnets:

- 10.10.112.0/20 in eu-west-1a.
- 10.10.128.0/20 in eu-west-1b.
- 10.10.144.0/20 in eu-west-1c.

The database must not receive a public IP address or direct public traffic.

## Access

Access must be restricted to approved application security groups and
authorized task identities.

Application authorization remains separate from database network access.

## Security

The database must use:

- Encryption at rest.
- Encryption in transit.
- Least-privilege database roles.
- Secret-managed credentials.
- Audit logging where required.
- Environment-specific isolation.
- Controlled administrative access.

## Terraform Boundary

- No Aurora cluster is created.
- No database instance is created.
- No subnet group is created.
- No parameter group is created.
- No secret is created.
- No security group is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No primary application database, cluster, instance, policy or database
resource was created by this document.