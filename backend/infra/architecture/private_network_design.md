# LinkCraftor Development Private Network Design

## Phase
5.1.4 — Private Network Design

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

## Private Network Purpose

The private network contains LinkCraftor services that must not receive
direct inbound traffic from the public internet.

Private services include:

- Backend APIs after public-edge termination.
- Universal runtime services.
- Pipeline workers.
- Background and scheduled processing.
- Internal orchestration services.
- Databases and persistent state services.
- Internal control-plane services.

## Private Network Tiers

### Private Application Tier

The private application tier contains:

- Backend application services.
- Internal APIs.
- Universal runtime services.
- Application-facing processing components.

Application services receive traffic only from authorized public-edge
components or approved internal service identities.

### Private Worker Tier

The private worker tier contains:

- Queue consumers.
- Document-processing workers.
- Linking and semantic-processing workers.
- Scheduled jobs.
- Background pipeline services.

Workers do not receive direct public ingress. They communicate through
approved internal service channels and managed queue or event interfaces.

### Private Data Tier

The private data tier contains:

- Databases.
- Persistent runtime state.
- Internal data stores.
- Search and indexing services where required.
- Other stateful infrastructure.

The data tier must not receive direct public traffic. Inbound access is
restricted to explicitly authorized application and worker services.

## Availability-Zone Distribution

Private application, worker and data capacity is designed for
distribution across the three target Availability Zones.

- eu-west-1a
- eu-west-1b
- eu-west-1c

Exact subnet CIDRs and per-tier subnet assignments are deferred to
Phase 5.1.5.

## Addressing

- VPC CIDR: 10.10.0.0/16
- Private subnet CIDRs: deferred to Phase 5.1.5
- Cross-environment address registry: Phase 5.1.6
- No private subnet may overlap another subnet.
- No private subnet may overlap the VPC or an approved connected network.

## Public Exposure Rules

- Private workloads do not receive public IPv4 addresses by default.
- Databases remain private.
- Workers remain private.
- Universal runtime services remain private.
- Private application instances are not directly internet-facing.
- Public traffic must terminate at the approved public edge before
  reaching private application targets.

## Outbound Connectivity

Private outbound access is controlled and is not granted by default.

Potential controlled outbound mechanisms include:

- NAT Gateway for approved internet-bound workloads.
- VPC endpoints for supported AWS services.
- Private service-to-service communication.
- Explicit egress security-group and network ACL policies.

NAT Gateway placement and routing are deferred to the approved routing
implementation and private subnet design.

Private service endpoints are addressed in Phase 5.1.8.

## Internal Communication

Internal communication must use:

- Private IP addressing.
- Security-group-controlled traffic.
- Internal DNS and service discovery.
- Authorized service identities.
- Explicit service ports and protocols.

No broad unrestricted east-west access is authorized by this design.

## Security Boundaries

- Public ingress and private service networks are separated.
- Application, worker and data tiers are logically separated.
- Data services accept traffic only from authorized private tiers.
- Cross-environment connectivity is denied by default.
- No VPC peering, Transit Gateway, VPN or Direct Connect is enabled.
- Network flow logging and detailed segmentation are addressed in later
  networking phases.

## Terraform Boundary

- Existing Terraform backend and provider contracts are preserved.
- No private subnet, route table, NAT Gateway, endpoint or security-group
  resource is added by this document.
- Terraform apply is not authorized by this document.
- Exact implementation is subject to the later networking qualification
  steps.

## Phase Dependencies

- Subnet architecture: Phase 5.1.5
- Network address management: Phase 5.1.6
- Internal DNS and service discovery: Phase 5.1.7
- Private service endpoints: Phase 5.1.8
- Network isolation and segmentation: Phase 5.1.9
- Networking certification: Phase 5.1.10

## Deployment Status

No private subnet, route table, NAT Gateway, endpoint, security group,
network ACL or other private AWS network resource was created by this
document.