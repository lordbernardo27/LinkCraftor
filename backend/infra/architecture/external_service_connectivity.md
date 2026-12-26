# LinkCraftor Development External Service Connectivity

## Phase
6.1.8 — External Service Connectivity

## Status
DESIGN BASELINE — Not deployed

## Environment

- Provider: AWS
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Region: eu-west-1
- VPC CIDR: 10.10.0.0/16

## Purpose

External connectivity covers approved communication between LinkCraftor
and services outside the VPC.

All external destinations must be registered, authenticated, monitored
and restricted to the required protocol and port.

## Connectivity Path

The preferred outbound path is:

1. Private workload.
2. Private route table.
3. AWS Network Firewall endpoint.
4. Same-AZ NAT Gateway where required.
5. Internet Gateway.
6. Approved external destination.

Supported AWS services should use VPC endpoints instead of NAT whenever
appropriate.

## External Categories

Potential approved destinations include:

- Payment providers.
- Email delivery services.
- Customer-authorized APIs.
- External processing services.
- Webhook destinations.
- Verified package registries.

## Destination Registry

Each destination must record:

- DNS name or IP range.
- Service owner.
- LinkCraftor workload owner.
- Business purpose.
- Protocol and port.
- Direction.
- Authentication method.
- Data classification.
- Monitoring requirement.
- Review and expiry date.

Unregistered destinations are denied by default.

## Inbound External Traffic

External inbound traffic must terminate at the approved public edge.

External systems must not connect directly to workers, databases, runtime
services or private application instances.

Inbound webhook traffic requires TLS, sender validation, signature
validation where applicable, rate limiting and application authorization.

## Data Protection

Each connection must define what data leaves LinkCraftor, why it leaves,
where it goes, how it is encrypted and how failures and retries are
handled.

## Environment Isolation

DEVELOPMENT endpoints and credentials must remain separate from TESTING,
STAGING, PRODUCTION, SANDBOX, SIMULATION LAB, us-east-1 disaster
recovery and af-south-1 future expansion.

## Terraform Boundary

No external route, firewall rule, NAT rule, DNS record, endpoint or
integration is created by this document. Terraform apply is not
authorized.

## Deployment Status

No external connectivity resource or integration was created by this
document.