# LinkCraftor Cloud Network Architecture

## Phase
5.1.1 — Network Architecture

## Status
DESIGN BASELINE — Not deployed

## Cloud Foundation
- Provider: AWS
- Initial environment: DEVELOPMENT
- Account: 569539927870
- Primary region: eu-west-1
- Disaster recovery region: us-east-1 (future separate design)
- Future expansion region: af-south-1 (deployment deferred)

## Network Topology
- Dedicated VPC per isolated environment/account.
- Multi-Availability-Zone deployment.
- Target three Availability Zones, subject to availability.
- No shared development and production VPC.
- Private-by-default application architecture.

## Logical Network Tiers

### Public Ingress
- Public-facing load balancing when required.
- No direct public exposure of application workers or databases.
- Internet routing implemented under Phase 6.

### Private Application Tier
- Backend APIs.
- Universal runtime.
- Worker services.
- Background and scheduled processing.
- Internal service communication.

### Private Data Tier
- Databases and persistent state services.
- No direct inbound access from the public internet.
- Access restricted to authorized service identities and networks.

## Address Management
- IPv4 CIDR assignments pending verified allocation.
- No overlapping VPC or subnet address ranges.
- Reserve capacity for future workloads and expansion.
- IPv6 adoption requires a separate approved design decision.

## Internal Connectivity
- VPC-native DNS and service discovery.
- Private service endpoints where appropriate.
- Explicit network segmentation.
- Cross-environment connectivity denied by default.

## Security Boundaries
- No public IPs for private workloads.
- Least-privilege network access.
- Separation of ingress, application and data tiers.
- Egress policies and network flow logging implemented in Phase 6.

## Infrastructure Delivery
- Terraform-managed infrastructure.
- Existing remote state and account boundaries preserved.
- Changes require reviewed and qualified Terraform plans.
- No operational CI/CD apply authorization currently enabled.

## Remaining Phase 5 Work
- VPC design and approved address allocation.
- Public and private network design.
- Subnet allocation across Availability Zones.
- Internal DNS and private endpoints.
- Network segmentation.
- Networking certification.

## Phase 5 Integration Gate
Confirm connections required by subsequent connectivity, edge,
compute and data infrastructure phases. Do not activate workloads
until their necessary networking and security dependencies pass.

## Deployment Status
No AWS network infrastructure deployed by this document.