# LinkCraftor Universal Runtime Database Infrastructure

## Phase

11.1.2 — Universal Runtime Database Infrastructure

## Status

DESIGN BASELINE — Not deployed

## Selected AWS Service

- Amazon Aurora PostgreSQL-Compatible
- Environment: DEVELOPMENT
- Primary region: eu-west-1
- Database tier: Private data subnets

## Purpose

The universal runtime database stores durable state required by LinkCraftor
runtime and processing services.

Potential data includes:

- Runtime registrations.
- Execution state.
- Pipeline state.
- Processing checkpoints.
- Semantic processing metadata.
- Runtime configuration.
- Service lifecycle state.
- Recovery metadata.

## Isolation

Runtime database state must remain separate from primary application state
where different service ownership, scaling or failure boundaries exist.

Runtime services must not receive unrestricted access to application
database schemas.

## Access

Access must use:

- Dedicated database roles.
- Dedicated ECS task roles.
- Private network paths.
- Explicit security-group rules.
- Approved secret retrieval.
- Audited access.

## Availability

Runtime database infrastructure must support multi-Availability-Zone
operation and controlled failover.

## Terraform Boundary

- No Aurora cluster is created.
- No database instance is created.
- No schema is created.
- No database role is created.
- No secret is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No runtime database, cluster, instance, schema, role or other database
resource was created by this document.