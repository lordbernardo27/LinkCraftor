# LinkCraftor Development NAT Gateway Architecture

## Phase
6.1.2 — NAT Gateway Architecture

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

NAT Gateways provide controlled outbound IPv4 connectivity for approved
private workloads that must reach destinations outside the VPC.

NAT Gateways do not provide unsolicited inbound access to private
workloads.

## NAT Gateway Topology

The target architecture uses one NAT Gateway per Availability Zone:

| Availability Zone | NAT Gateway placement |
|---|---|
| eu-west-1a | Public ingress subnet in eu-west-1a |
| eu-west-1b | Public ingress subnet in eu-west-1b |
| eu-west-1c | Public ingress subnet in eu-west-1c |

Each NAT Gateway requires an Elastic IP address.

NAT Gateways must be deployed only in the dedicated LinkCraftor
DEVELOPMENT VPC and must not be placed in the existing AWS default VPC.

## Availability and Failure Isolation

Each private route table should use the NAT Gateway in the same
Availability Zone where practical.

This provides:

- Reduced cross-AZ dependency.
- Reduced cross-AZ data-transfer exposure.
- Continued outbound operation when another Availability Zone has a
  NAT Gateway failure.
- Clear failure isolation.

A single shared NAT Gateway is not the target architecture for the
multi-AZ LinkCraftor platform.

## Private Subnet Consumers

Approved consumers may include:

### Private Application Subnets

- 10.10.16.0/20
- 10.10.32.0/20
- 10.10.48.0/20

Application services may use NAT for explicitly approved external
connectivity when a private AWS service endpoint is unavailable or
inappropriate.

### Private Worker Subnets

- 10.10.64.0/20
- 10.10.80.0/20
- 10.10.96.0/20

Workers may use NAT for approved external APIs, package retrieval,
webhook delivery or other documented outbound dependencies.

### Private Data Subnets

- 10.10.112.0/20
- 10.10.128.0/20
- 10.10.144.0/20

Data subnets must not receive general internet egress by default.

Any data-tier outbound requirement requires a separate documented
justification and controlled route.

## NAT Routing Model

The intended route is:

1. Private workload.
2. Private subnet route table.
3. Same-AZ NAT Gateway.
4. Public subnet route table.
5. Internet Gateway.
6. Approved external destination.

The NAT Gateway must not be used as a substitute for private access to
supported AWS services.

## AWS Service Access Preference

The following preference order applies:

1. VPC gateway endpoint where supported.
2. VPC interface endpoint where justified.
3. NAT Gateway for approved external or unsupported service access.
4. Direct Internet Gateway routing for private workloads is prohibited.

Private service endpoints are defined in Phase 5.1.8.

## Inbound Restrictions

NAT Gateways do not authorize direct inbound connections to private
workloads.

The following remain prohibited:

- Public clients initiating connections to private application services
  through NAT.
- Public clients initiating connections to workers through NAT.
- Public clients initiating connections to databases through NAT.
- Use of NAT as a public application entry point.

Public ingress must use the approved Internet Gateway and public edge
architecture.

## Egress Controls

NAT routing alone does not authorize all outbound traffic.

Outbound access must also be controlled by:

- Security groups.
- Network ACLs.
- Firewall policies where approved.
- DNS and service-discovery controls.
- IAM and application authorization.
- Destination allowlists or approved service policies.
- Flow logging and monitoring.

Controlled outbound connectivity is defined in Phase 6.1.3.

## Elastic IP Requirements

Each deployed NAT Gateway must have:

- One explicitly allocated Elastic IP.
- A recorded environment and Availability Zone owner.
- Cost and lifecycle tracking.
- Recovery and replacement procedures.
- No reuse across isolated environments without an approved migration.

Elastic IP allocation and NAT Gateway creation require a reviewed
Terraform plan.

## Cost and Capacity

NAT Gateways incur hourly and data-processing charges.

The implementation must:

- Avoid unnecessary NAT traffic for AWS services available through
  private endpoints.
- Monitor bytes processed.
- Monitor per-AZ utilization.
- Define scaling and failure thresholds.
- Include NAT Gateway costs in development and production planning.
- Prevent accidental use by data services.

## Environment Isolation

DEVELOPMENT NAT Gateways must remain isolated from:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.
- Disaster recovery in us-east-1.
- Future expansion in af-south-1.

No NAT Gateway, Elastic IP, route table or route may be shared across
isolated environments without an approved architecture.

## Terraform Boundary

- Existing Terraform backend and provider contracts are preserved.
- No NAT Gateway resource is added by this document.
- No Elastic IP is allocated.
- No route table is created.
- No private route is created.
- No public route is created.
- No subnet association is changed.
- Terraform apply is not authorized by this document.

## Phase Dependencies

- Controlled Outbound Connectivity: Phase 6.1.3
- Firewall Infrastructure: Phase 6.1.4
- Security Group Architecture: Phase 6.1.5
- Network Access Control Policies: Phase 6.1.6
- Network Flow Logging: Phase 6.1.9
- Connectivity Certification: Phase 6.1.10

## Deployment Status

No NAT Gateway, Elastic IP, route table, NAT route, subnet association
or other AWS egress resource was created by this document.