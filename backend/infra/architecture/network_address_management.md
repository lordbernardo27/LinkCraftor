# LinkCraftor Network Address Management

## Phase
5.1.6 — Network Address Management

## Status
DESIGN BASELINE — Not deployed

## Purpose

This document defines the canonical LinkCraftor private IPv4 address
registry and prevents overlapping network allocations across isolated
environments and future regional infrastructure.

## Address Management Authority

- Address family: IPv4
- Enterprise private address space: RFC 1918
- Primary allocation space: 10.0.0.0/8
- AWS VPC IPAM: not deployed
- Current source of truth: approved architecture and address registry
- Automatic address allocation: not enabled
- Unverified ranges must not be provisioned

## Regional Allocation Plan

Regional supernets are reserved for future non-overlapping allocations.

| Region | Role | Reserved supernet | Status |
|---|---|---|---|
| eu-west-1 | Primary | 10.0.0.0/12 | Active design region |
| us-east-1 | Disaster recovery | 10.16.0.0/12 | Deferred |
| af-south-1 | Future expansion | 10.32.0.0/12 | Deferred |

The regional supernets are planning boundaries. They are not AWS VPC
resources and have not been provisioned.

## Primary Region Environment Registry

The following /16 blocks are reserved for separate environment VPCs
within the eu-west-1 planning supernet.

| Environment | Reserved VPC CIDR | Status |
|---|---|---|
| DEVELOPMENT | 10.10.0.0/16 | Design baseline created |
| TESTING | 10.20.0.0/16 | Reserved, not deployed |
| STAGING | 10.30.0.0/16 | Reserved, not deployed |
| PRODUCTION | 10.40.0.0/16 | Reserved, not deployed |
| SHARED SERVICES | 10.50.0.0/16 | Reserved, not deployed |
| SANDBOX | 10.60.0.0/16 | Reserved, not deployed |
| SIMULATION LAB | 10.70.0.0/16 | Reserved, not deployed |

Only the DEVELOPMENT VPC allocation is currently established as a
Phase 5 design baseline.

## Development Allocation

- Environment: DEVELOPMENT
- AWS account: 569539927870
- Region: eu-west-1
- VPC CIDR: 10.10.0.0/16
- Existing default VPC: 172.31.0.0/16
- Dedicated LinkCraftor VPC: not yet deployed

The existing AWS default VPC remains outside the LinkCraftor address
registry and must not be modified by this phase.

## Development Subnet Allocation

| Tier | eu-west-1a | eu-west-1b | eu-west-1c |
|---|---|---|---|
| Public ingress | 10.10.0.0/24 | 10.10.1.0/24 | 10.10.2.0/24 |
| Private application | 10.10.16.0/20 | 10.10.32.0/20 | 10.10.48.0/20 |
| Private workers | 10.10.64.0/20 | 10.10.80.0/20 | 10.10.96.0/20 |
| Private data | 10.10.112.0/20 | 10.10.128.0/20 | 10.10.144.0/20 |

Reserved development capacity:

- 10.10.160.0/20
- 10.10.176.0/20
- 10.10.192.0/20
- 10.10.208.0/20
- 10.10.224.0/20
- 10.10.240.0/20

## Allocation Rules

1. A VPC CIDR must be registered before provisioning.
2. A subnet CIDR must be registered before provisioning.
3. No CIDR may overlap another approved VPC or subnet.
4. No CIDR may overlap a connected or potentially connected network.
5. Development, testing, staging, production and sandbox networks remain
   separately addressable.
6. Cross-environment connectivity is denied unless separately approved.
7. Reserved ranges cannot be consumed without an address-registry update.
8. Unused ranges must remain reserved rather than silently reassigned.
9. Region-specific ranges must remain non-overlapping.
10. Future VPC peering, Transit Gateway, VPN or Direct Connect designs
    must validate this registry before implementation.

## AWS IPAM Status

- AWS IPAM discovered in DEVELOPMENT account: none
- IPAM pool: not deployed
- IPAM automation: not enabled
- IPAM adoption: deferred until centralized address governance is
  separately approved

The absence of AWS IPAM does not authorize unregistered address use.

## Validation Requirements

Before any VPC or subnet provisioning:

- Confirm the target account.
- Confirm the target region.
- Confirm the VPC CIDR against this registry.
- Confirm every subnet is contained within the VPC CIDR.
- Confirm all subnet CIDRs are unique and non-overlapping.
- Confirm no connected-network conflict exists.
- Record the resulting AWS resource IDs after successful provisioning.
- Update the registry only after verified deployment evidence.

## Terraform Boundary

- Existing Terraform backend and provider contracts are preserved.
- No Terraform networking resources are added by this document.
- No AWS IPAM resource is created.
- No VPC or subnet is created.
- Terraform apply is not authorized by this document.

## Deployment Status

This document creates an address-management baseline only. It does not
create or modify AWS VPCs, subnets, IPAM pools, routes, gateways or any
other infrastructure.