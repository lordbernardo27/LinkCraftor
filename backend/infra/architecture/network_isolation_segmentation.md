# LinkCraftor Development Network Isolation and Segmentation

## Phase
5.1.9 — Network Isolation and Segmentation

## Status
DESIGN BASELINE — Not deployed

## Environment Binding

- Environment: DEVELOPMENT
- AWS account: 569539927870
- Region: eu-west-1
- Region role: primary
- VPC CIDR: 10.10.0.0/16
- Availability Zones:
  - eu-west-1a
  - eu-west-1b
  - eu-west-1c

## Segmentation Objectives

The network must:

- Separate public ingress from private workloads.
- Separate application, worker and data tiers.
- Prevent direct public access to private services.
- Restrict east-west traffic to approved service paths.
- Deny cross-environment access by default.
- Preserve multi-Availability-Zone operation.
- Support identity-aware authorization in addition to network controls.

Network reachability does not by itself authorize an operation.

## Logical Segments

### Public Ingress Segment

Subnets:

- 10.10.0.0/24
- 10.10.1.0/24
- 10.10.2.0/24

Permitted purpose:

- Internet-facing load balancers.
- Explicitly approved edge components.

Prohibited workloads:

- Databases.
- Workers.
- Universal runtime nodes.
- Directly exposed application instances.
- Persistent state services.

### Private Application Segment

Subnets:

- 10.10.16.0/20
- 10.10.32.0/20
- 10.10.48.0/20

Permitted purpose:

- Backend APIs.
- Internal APIs.
- Universal runtime application services.
- Application-facing processing services.

Inbound traffic is limited to approved public-edge components and
authorized internal services.

### Private Worker Segment

Subnets:

- 10.10.64.0/20
- 10.10.80.0/20
- 10.10.96.0/20

Permitted purpose:

- Queue consumers.
- Document-processing workers.
- Linking and semantic-processing workers.
- Scheduled and background services.

Workers do not receive direct public ingress.

### Private Data Segment

Subnets:

- 10.10.112.0/20
- 10.10.128.0/20
- 10.10.144.0/20

Permitted purpose:

- Databases.
- Persistent runtime state.
- Internal data services.
- Search and indexing services where approved.

The data segment does not accept direct public traffic.

## Approved Traffic Matrix

| Source | Destination | Allowed purpose | Default |
|---|---|---|---|
| Public edge | Private application | Approved application listeners | Deny |
| Public edge | Private workers | None | Deny |
| Public edge | Private data | None | Deny |
| Private application | Private workers | Approved queue or service ports | Deny |
| Private application | Private data | Approved database/service ports | Deny |
| Private workers | Private data | Approved database/service ports | Deny |
| Private workers | Private application | Approved callback/control ports only | Deny |
| Private workloads | VPC endpoints | Approved AWS service access | Deny |
| Private workloads | Internet | Approved egress only | Deny |
| Any environment | Other environment | No default path | Deny |

Every allowed path requires a documented service owner, protocol,
destination port, source identity and operational justification.

## Route-Table Segmentation

The final implementation should use separate route-table associations
for the principal network segments:

- Public ingress route tables.
- Private application route tables.
- Private worker route tables.
- Private data route tables.
- Endpoint-specific route associations where required.

Route tables must not be used to create unintended paths between
environments or tiers.

The following are not enabled by this design:

- VPC peering.
- Transit Gateway.
- VPN.
- Direct Connect.
- Cross-region private routing.

## Security Group Model

Security groups provide stateful workload-level controls.

Proposed security-group boundaries:

- `lc-dev-public-edge`
- `lc-dev-private-app`
- `lc-dev-private-workers`
- `lc-dev-private-data`
- `lc-dev-vpc-endpoints`
- `lc-dev-management`, only if later approved

Rules must reference security groups or approved managed prefix lists
where possible instead of broad CIDR ranges.

Examples:

- Application ingress accepts only from the public-edge group or approved
  internal service groups.
- Worker ingress accepts only from authorized application, queue or
  orchestration groups.
- Data ingress accepts only from approved application and worker groups.
- Endpoint ingress accepts only from approved private workload groups.
- Public ingress does not receive access to data or worker groups.

## Network ACL Model

Network ACLs provide coarse stateless subnet-level protection.

Requirements:

- Public and private subnet classes must have separately reviewed ACLs.
- ACL rules must allow required return traffic because ACLs are stateless.
- ACLs must not be treated as the only security boundary.
- ACL changes require reviewed source and destination justification.
- Default broad allow behavior is not accepted as a final production
  posture.
- Network ACLs must remain compatible with load balancers, endpoints,
  DNS, health checks and approved application ports.

## Data-Tier Protection

The data tier requires additional restrictions:

- No direct route from public ingress to data subnets.
- No public IP addresses.
- No unrestricted application-to-data access.
- Only approved database and service ports are reachable.
- Administrative access must use an approved private management path.
- Data access remains subject to identity and database authorization.
- Secrets and encryption-key access remain separately controlled.

## Egress Controls

Private workloads must not have unrestricted internet egress.

Egress must be categorized as:

- AWS service access through private endpoints where available.
- Approved internet access through controlled NAT when required.
- Internal service communication through private routing.
- Denied traffic for all other destinations.

Egress policies must identify the workload, destination, port, protocol,
business purpose and monitoring requirement.

## Environment Isolation

Development must remain isolated from:

- Testing.
- Staging.
- Production.
- Sandbox.
- Simulation Lab.
- Disaster recovery.
- Future regional environments.

No shared route table, hosted zone, endpoint association or security
group rule may unintentionally connect isolated environments.

## Observability and Audit

The final network implementation must support:

- VPC Flow Logs.
- Security-group rule review.
- Route-table review.
- Network ACL review.
- Endpoint access logging where supported.
- DNS query visibility where required.
- Alerting for denied or anomalous traffic.
- Evidence of approved changes.

Observability implementation and operational aggregation are addressed
through the applicable infrastructure monitoring and Owner Control Tower
workstreams.

## Terraform Boundary

- Existing Terraform backend and provider contracts are preserved.
- No security group is created by this document.
- No network ACL is created or modified.
- No route table is created or modified.
- No flow log is created.
- No VPC peering, Transit Gateway, VPN or Direct Connect is enabled.
- Terraform apply is not authorized by this document.

## Phase 5.1.10 Certification Requirements

Before networking certification:

- Verify every subnet belongs to the correct segment.
- Verify public ingress cannot directly reach workers or data.
- Verify data access is limited to approved private sources.
- Verify cross-environment connectivity is denied.
- Verify private workloads have no unintended public exposure.
- Verify endpoint access is restricted.
- Verify route tables, security groups and ACLs are consistent.
- Capture read-only AWS evidence and Terraform plan evidence.

## Deployment Status

No route table, security group, network ACL, flow log, peering
connection, Transit Gateway, VPN, Direct Connect or other isolation
resource was created by this document.