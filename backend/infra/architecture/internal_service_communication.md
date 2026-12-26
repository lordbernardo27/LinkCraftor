# LinkCraftor Development Internal Service Communication

## Phase
6.1.7 — Internal Service Communication

## Status
DESIGN BASELINE — Not deployed

## Environment

- Provider: AWS
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Region: eu-west-1
- VPC CIDR: 10.10.0.0/16
- Private DNS namespace: internal.dev.linkcraftor.com

## Purpose

LinkCraftor services communicate through private network paths,
internal DNS, security groups and approved service identities.

## Approved Relationships

- Public edge → private application: approved application listeners only.
- Application → orchestration: approved private service ports.
- Application → queue: approved job-submission paths.
- Worker → queue: authorized queue-consumption paths.
- Worker → data: approved database or service ports.
- Application → data: approved application data ports.
- Runtime → internal control services: approved private control paths.

## Prohibited Relationships

- Public edge → workers.
- Public edge → databases.
- Public edge → persistent state.
- Unapproved worker-to-worker traffic.
- Broad VPC-wide east-west access.
- Cross-environment service discovery.
- Public routing for internal service communication.

## Service Discovery

Internal services may use:

- AmazonProvidedDNS.
- Private Route 53 namespaces.
- AWS Cloud Map.
- Private load-balancer names.

Reserved namespace:

internal.dev.linkcraftor.com

## Communication Requirements

Every internal path must identify:

- Source service.
- Destination service.
- Protocol.
- Port.
- Direction.
- Security-group relationship.
- Service identity.
- Business purpose.
- Monitoring requirement.

Network reachability does not replace application authorization.

## Resilience

Critical communication should support multi-AZ operation, health-aware
discovery, timeouts, bounded retries, circuit breaking and failure
visibility.

## Terraform Boundary

No DNS record, Cloud Map registration, internal load balancer, security
rule or route is created by this document. Terraform apply is not
authorized.

## Deployment Status

No internal service communication resource was created by this document.