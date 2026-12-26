# LinkCraftor Development Subnet Architecture

## Phase
5.1.5 — Subnet Architecture

## Status
DESIGN BASELINE — Not deployed

## Environment Binding

- Environment: DEVELOPMENT
- AWS account: 569539927870
- Region: eu-west-1
- Region role: primary
- VPC CIDR: 10.10.0.0/16

## Availability Zones

- eu-west-1a
- eu-west-1b
- eu-west-1c

## Subnet Allocation

### Public Ingress Subnets

| Availability Zone | CIDR | Purpose |
|---|---|---|
| eu-west-1a | 10.10.0.0/24 | Public ingress |
| eu-west-1b | 10.10.1.0/24 | Public ingress |
| eu-west-1c | 10.10.2.0/24 | Public ingress |

Public subnets may contain approved internet-facing load balancers
and other explicitly authorized edge components.

### Private Application Subnets

| Availability Zone | CIDR | Purpose |
|---|---|---|
| eu-west-1a | 10.10.16.0/20 | APIs and application services |
| eu-west-1b | 10.10.32.0/20 | APIs and application services |
| eu-west-1c | 10.10.48.0/20 | APIs and application services |

These subnets contain private backend services, internal APIs and
universal runtime application components.

### Private Worker Subnets

| Availability Zone | CIDR | Purpose |
|---|---|---|
| eu-west-1a | 10.10.64.0/20 | Workers and queue consumers |
| eu-west-1b | 10.10.80.0/20 | Workers and queue consumers |
| eu-west-1c | 10.10.96.0/20 | Workers and queue consumers |

These subnets contain background processing, scheduled jobs and
pipeline workers. They do not receive direct public ingress.

### Private Data Subnets

| Availability Zone | CIDR | Purpose |
|---|---|---|
| eu-west-1a | 10.10.112.0/20 | Databases and persistent state |
| eu-west-1b | 10.10.128.0/20 | Databases and persistent state |
| eu-west-1c | 10.10.144.0/20 | Databases and persistent state |

These subnets contain private data services and persistent state.
They must not receive direct public traffic.

## Reserved VPC Address Space

The following ranges remain reserved for later approved use:

- 10.10.160.0/20
- 10.10.176.0/20
- 10.10.192.0/20
- 10.10.208.0/20
- 10.10.224.0/20
- 10.10.240.0/20

Potential future uses include:

- Private service endpoint placement.
- Internal management services.
- Specialized runtime capacity.
- Expansion of application or worker tiers.
- Additional approved infrastructure services.

Reserved ranges are not subnets and are not provisioned by this document.

## Allocation Invariants

- Every subnet is contained within 10.10.0.0/16.
- No subnet overlaps another subnet.
- Public and private subnet ranges are separate.
- Application, worker and data ranges are separate.
- Each principal tier is represented in all three Availability Zones.
- Private workloads must not receive public IPv4 addresses by default.
- Exact route-table associations are addressed in later networking steps.

## Capacity

- Public ingress subnet size: /24 per Availability Zone.
- Private application subnet size: /20 per Availability Zone.
- Private worker subnet size: /20 per Availability Zone.
- Private data subnet size: /20 per Availability Zone.
- Private /20 subnets provide approximately 4,096 IPv4 addresses each
  before AWS subnet reservations.
- Public /24 subnets provide approximately 256 IPv4 addresses each
  before AWS subnet reservations.

## Routing Boundary

This document defines address allocation only.

It does not create or assign:

- Route tables.
- Internet Gateway routes.
- NAT Gateway routes.
- Network ACLs.
- Security groups.
- VPC endpoints.
- Load balancers.

## Terraform Boundary

- Existing Terraform backend and provider contracts are preserved.
- No subnet resources are added by this document.
- No AWS resources are created or modified.
- Terraform apply is not authorized by this document.

## Phase Dependencies

- Network address management: Phase 5.1.6
- Internal DNS and service discovery: Phase 5.1.7
- Private service endpoints: Phase 5.1.8
- Network isolation and segmentation: Phase 5.1.9
- Networking certification: Phase 5.1.10

## Deployment Status

No VPC subnet or other AWS network resource was created by this
document.