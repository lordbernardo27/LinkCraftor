# LinkCraftor Development Public Network Design

## Phase
5.1.3 — Public Network Design

## Status
DESIGN BASELINE — Not deployed

## Environment Binding

- Environment: DEVELOPMENT
- AWS account: 569539927870
- Region: eu-west-1
- Region role: primary
- VPC CIDR: 10.10.0.0/16
- Target Availability Zones:
  - eu-west-1a
  - eu-west-1b
  - eu-west-1c

## Public Network Purpose

The public network provides a controlled ingress boundary for services
that must receive traffic from the public internet.

Public networking is limited to explicitly authorized edge components.
Application services, workers, runtime services, databases and persistent
state remain private.

## Public Subnet Architecture

- Public ingress subnets will be distributed across the three target
  Availability Zones.
- Public subnet CIDRs are deferred to Phase 5.1.5.
- Public subnets may host authorized internet-facing load balancers.
- Private application, worker and data services must not be placed in
  public subnets.
- Private workloads must not receive public IPv4 addresses by default.

## Internet Gateway Boundary

- A dedicated Internet Gateway will provide the VPC's public ingress
  boundary when public networking is provisioned.
- Public route tables will contain an explicit default route to the
  Internet Gateway.
- Internet Gateway provisioning is deferred until the approved
  networking implementation step.
- No Internet Gateway is created by this design document.

## Public Entry Components

Potential public entry components include:

- Internet-facing Application Load Balancer.
- Other explicitly approved AWS edge services.
- TLS termination at the approved public edge.
- Controlled forwarding to private application targets.

The public edge must not provide direct network access to databases,
workers or internal runtime services.

## Traffic Boundaries

Inbound public traffic:

- Terminates at an approved public edge component.
- Is restricted by security groups and listener policies.
- Is forwarded only to authorized private application targets.

Outbound public traffic:

- Is not granted to private workloads by this document.
- NAT Gateway design, if required, is handled with the private network
  design and later routing phases.

Cross-environment traffic:

- Denied by default.
- No VPC peering, Transit Gateway, VPN or Direct Connect is enabled.

## Availability and Resilience

- Public ingress is designed for deployment across three Availability
  Zones.
- The public edge must remain available if one Availability Zone fails.
- Availability Zone-specific subnet allocation is deferred to Phase 5.1.5.
- Load balancer provisioning is outside this design document.

## Security Requirements

- No direct public exposure of application instances.
- No public exposure of databases or persistent state.
- No public exposure of workers or universal runtime nodes.
- Least-privilege ingress rules.
- TLS is required for production-grade public endpoints.
- Network flow logging and detailed egress controls are addressed in
  later networking and security phases.

## Terraform Boundary

- Existing Terraform backend and provider contracts are preserved.
- No public network resources are added by this document.
- No Internet Gateway, subnet, route table, load balancer or NAT Gateway
  is created by this document.
- Terraform apply is not authorized by this document.

## Phase Dependencies

- Private network design: Phase 5.1.4
- Subnet architecture: Phase 5.1.5
- Network address management: Phase 5.1.6
- Network isolation and segmentation: Phase 5.1.9
- Networking certification: Phase 5.1.10

## Deployment Status

No public subnet, Internet Gateway, public route table, load balancer,
NAT Gateway or other public AWS network resource was created by this
document.