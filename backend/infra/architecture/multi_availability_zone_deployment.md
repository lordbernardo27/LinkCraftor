# LinkCraftor Multi-Availability-Zone Deployment Architecture

## Phase

16.1.2 — Multi-Availability-Zone Deployment

## Status

DESIGN BASELINE — Not deployed

## Primary Region

The primary region is eu-west-1 with target Availability Zones:

- eu-west-1a.
- eu-west-1b.
- eu-west-1c.

## Multi-AZ Components

Multi-AZ deployment applies to:

- Public load balancing.
- Internal load balancing.
- ECS services.
- Worker services.
- Databases.
- EFS where approved.
- NAT Gateways where approved.
- VPC endpoints where required.

## Requirements

Critical workloads must:

- Avoid single-AZ dependency.
- Distribute capacity across approved zones.
- Use health checks.
- Support task replacement.
- Maintain private network placement.
- Monitor zone-specific failures.

## Data Services

Database and storage replication must preserve data consistency and
support controlled failover.

## Terraform Boundary

- No Availability Zone resource is created.
- No subnet is created.
- No ECS service is created.
- No database is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No multi-AZ service, subnet, database, task or AWS resource was created by
this document.