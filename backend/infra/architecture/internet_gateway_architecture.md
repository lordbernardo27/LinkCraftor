# LinkCraftor Development Internet Gateway Architecture

## Phase
6.1.1 — Internet Gateway Architecture

## Status
DESIGN BASELINE — Not deployed

## Environment Binding

- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1
- Region role: primary
- Dedicated VPC CIDR: 10.10.0.0/16
- Target Availability Zones:
  - eu-west-1a
  - eu-west-1b
  - eu-west-1c

## Purpose

The Internet Gateway provides the controlled IPv4 boundary between the
future dedicated LinkCraftor DEVELOPMENT VPC and the public internet.

It is intended to support explicitly approved public ingress components,
such as an internet-facing load balancer, while private application,
worker and data services remain isolated.

## Internet Gateway Model

- One Internet Gateway per isolated VPC.
- The Internet Gateway must be attached only to the dedicated LinkCraftor
  DEVELOPMENT VPC.
- The existing AWS default VPC remains untouched.
- The Internet Gateway must not be shared with another environment.
- Internet Gateway attachment requires a reviewed Terraform plan and
  approved implementation.
- No Internet Gateway is created by this document.

## Public Route Boundary

Public ingress subnets may use a dedicated public route table containing:

- Local VPC route: 10.10.0.0/16.
- Default IPv4 route: 0.0.0.0/0 to the approved Internet Gateway.

The public route table may be associated only with the approved public
ingress subnets:

- 10.10.0.0/24
- 10.10.1.0/24
- 10.10.2.0/24

Exact route-table resources and associations are not created by this
document.

## Private Route Boundary

Private application, worker and data subnets must not use a direct
default route to the Internet Gateway.

The following subnet groups must not be directly associated with a
public Internet Gateway route table:

- Private application:
  - 10.10.16.0/20
  - 10.10.32.0/20
  - 10.10.48.0/20
- Private workers:
  - 10.10.64.0/20
  - 10.10.80.0/20
  - 10.10.96.0/20
- Private data:
  - 10.10.112.0/20
  - 10.10.128.0/20
  - 10.10.144.0/20

Private outbound internet access, if required, is handled through the
NAT Gateway and controlled egress designs in later Phase 6 steps.

## Public Ingress Boundary

The Internet Gateway does not directly expose private workloads.

Public traffic must follow this intended path:

1. Internet client.
2. Internet Gateway.
3. Approved public-facing load balancer or edge component.
4. Authorized private application target.
5. Application-controlled access to workers or data services.

The following services must not be directly reachable from the public
internet:

- Backend application instances.
- Universal runtime services.
- Pipeline workers.
- Databases.
- Persistent state services.
- Internal control-plane services.

## Public IP Requirements

- Public ingress components may require public IPv4 addresses.
- Private workloads must not receive public IPv4 addresses by default.
- Public IP assignment must be explicit and documented.
- Public IP assignment does not replace security-group, network ACL,
  identity or application authorization controls.

## IPv6 Boundary

- IPv6 is deferred.
- No IPv6 VPC CIDR is assigned by this design.
- No `::/0` route is authorized.
- IPv6 Internet Gateway routing must not be introduced without a separate
  approved design and security review.

## Security Responsibilities

An Internet Gateway is a routing boundary, not a firewall.

The following controls remain required:

- Security groups.
- Network ACLs.
- Public load-balancer listener policies.
- TLS termination and certificate controls.
- Application authentication and authorization.
- DDoS and edge protection where applicable.
- Flow logging and traffic monitoring.
- Controlled egress policies.

## Availability

The Internet Gateway is a VPC-level component. Public ingress
availability depends on distributing public subnets and approved edge
components across:

- eu-west-1a
- eu-west-1b
- eu-west-1c

A single-AZ public ingress design is not authorized for the target
LinkCraftor architecture.

## Environment Isolation

The DEVELOPMENT Internet Gateway must remain isolated from:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.
- Disaster recovery in us-east-1.
- Future expansion in af-south-1.

No VPC peering, Transit Gateway, VPN or Direct Connect connection is
enabled by this document.

## Terraform Boundary

- Existing Terraform backend and provider contracts are preserved.
- No Internet Gateway resource is added by this document.
- No VPC attachment is created.
- No route table is created.
- No route is created.
- No subnet association is changed.
- Terraform apply is not authorized by this document.

## Phase Dependencies

- NAT Gateway Architecture: Phase 6.1.2
- Controlled Outbound Connectivity: Phase 6.1.3
- Firewall Infrastructure: Phase 6.1.4
- Security Group Architecture: Phase 6.1.5
- Network Access Control Policies: Phase 6.1.6
- Network Flow Logging: Phase 6.1.9
- Connectivity Certification: Phase 6.1.10

## Deployment Status

No Internet Gateway, VPC attachment, public route table, default route,
subnet association or other AWS connectivity resource was created by
this document.