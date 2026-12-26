# LinkCraftor Development VPC Design

## Phase
5.1.2 — Virtual Private Cloud Design

## Status
DESIGN BASELINE — Not deployed

## Environment Binding
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1
- Region role: primary
- Disaster recovery region: us-east-1 (deferred)
- Future expansion region: af-south-1 (deferred)

## VPC Configuration

- VPC CIDR: 10.10.0.0/16
- Address family: IPv4
- Instance tenancy: default
- Target Availability Zones:
  - eu-west-1a
  - eu-west-1b
  - eu-west-1c
- DNS support: enabled
- DNS hostnames: enabled
- IPv6: deferred pending separate approved design
- Dedicated VPC: yes
- Shared default VPC: no

## Existing Network Boundary

The DEVELOPMENT account currently contains the AWS default VPC:

- Default VPC CIDR: 172.31.0.0/16
- Default VPC status: preserved
- Default VPC modification: not authorized

The LinkCraftor DEVELOPMENT VPC will be separate from and will not modify
the existing default VPC.

## Addressing Rationale

The 10.10.0.0/16 range is selected for the dedicated DEVELOPMENT VPC.
It does not overlap the existing DEVELOPMENT default VPC range of
172.31.0.0/16.

The /16 allocation provides capacity for:

- Public ingress subnets
- Private application and runtime subnets
- Private worker subnets
- Private data subnets
- VPC endpoint subnets or endpoint ENIs
- Future development services

Detailed subnet allocation is deferred to Phase 5.1.5.
The cross-environment address registry is deferred to Phase 5.1.6.

## Security and Isolation

- The default VPC remains untouched.
- No public IP assignment is intended for private workloads.
- No cross-environment connectivity is enabled by this design.
- No VPC peering, Transit Gateway, VPN, or Direct Connect is enabled.
- No internet gateway or NAT gateway is provisioned by this design.
- Public and private routing is deferred to the relevant networking phases.

## Terraform Boundary

- Existing Terraform backend and provider contracts are preserved.
- Existing account guard remains authoritative.
- Existing region validation remains authoritative.
- VPC resources are not yet added by this document.
- No Terraform apply is authorized by this document.

## Phase Dependencies

- Public network design: Phase 5.1.3
- Private network design: Phase 5.1.4
- Subnet architecture: Phase 5.1.5
- Network address management: Phase 5.1.6
- Internal DNS and service discovery: Phase 5.1.7
- Private service endpoints: Phase 5.1.8
- Network isolation and segmentation: Phase 5.1.9

## Deployment Status

No AWS VPC, subnet, route table, gateway, endpoint, or Terraform
network resource was created by this document.