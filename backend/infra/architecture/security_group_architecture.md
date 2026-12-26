# LinkCraftor Development Security Group Architecture

## Phase
6.1.5 — Security Group Architecture

## Status
DESIGN BASELINE — Not deployed

## Environment Binding

- Provider: AWS
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1
- Region role: primary
- Dedicated VPC CIDR: 10.10.0.0/16
- Availability Zones:
  - eu-west-1a
  - eu-west-1b
  - eu-west-1c

## Purpose

AWS security groups provide stateful, workload-level network controls
for LinkCraftor services.

Security groups must allow only the traffic required by the service
relationship. They must not be used as a substitute for IAM, application
authorization, network ACLs or AWS Network Firewall.

## Security Group Principles

- Default inbound deny.
- Explicit outbound rules.
- Least-privilege source and destination.
- Reference security groups instead of broad CIDRs where possible.
- No unrestricted public access to private workloads.
- No direct public access to data services.
- No cross-environment security-group references.
- Separate security groups by function and trust boundary.
- Every rule requires an owner and documented purpose.
- Rule changes require reviewed Terraform plans.

## Proposed Security Groups

### `lc-dev-public-edge`

Purpose:

- Internet-facing load balancers.
- Approved public ingress components.

Inbound:

- HTTPS from approved public sources.
- HTTP only where required for redirect or certificate validation.

Outbound:

- Approved private application target ports.
- Required health-check and operational destinations.

Prohibited:

- Direct access to worker subnets.
- Direct access to data subnets.
- General-purpose internet proxy behavior.

### `lc-dev-private-app`

Purpose:

- Backend APIs.
- Internal application services.
- Universal runtime application components.

Inbound:

- Approved listeners from `lc-dev-public-edge`.
- Approved internal service groups.
- Approved internal load balancer sources where applicable.

Outbound:

- Approved workers and orchestration services.
- Approved data services.
- Approved VPC endpoints.
- Approved AWS Network Firewall egress path.
- Approved NAT-based external destinations.

Prohibited:

- Unrestricted inbound from the internet.
- Unrestricted outbound to arbitrary destinations.

### `lc-dev-private-workers`

Purpose:

- Queue consumers.
- Document-processing workers.
- Linking and semantic-processing workers.
- Scheduled and background processing.

Inbound:

- Approved application or orchestration security groups.
- Approved queue or service-control paths.

Outbound:

- Approved queues and event services.
- Approved object storage endpoints.
- Approved secrets and key-management endpoints.
- Approved data services.
- Approved external destinations through inspected egress.

Prohibited:

- Direct public inbound access.
- Unrestricted internet access.
- Unapproved worker-to-worker communication.

### `lc-dev-private-data`

Purpose:

- Databases.
- Persistent runtime state.
- Internal data services.
- Search and indexing services.

Inbound:

- Only approved application security groups.
- Only approved worker security groups.
- Only documented database or service ports.

Outbound:

- Private AWS endpoints where required.
- Approved backup, replication or operational destinations.
- No general internet access by default.

Prohibited:

- Public inbound traffic.
- Public IP assignment.
- Broad VPC-wide inbound access.
- Direct access from the public edge.

### `lc-dev-vpc-endpoints`

Purpose:

- Interface VPC endpoint network interfaces.

Inbound:

- Only from approved private application and worker groups.
- Only on the required endpoint service ports.

Outbound:

- Controlled by the endpoint service and associated policies.

### `lc-dev-firewall-support`

Purpose:

- Supporting resources required by the AWS Network Firewall
  implementation, where applicable.

Rules:

- Must be limited to approved firewall endpoint and routing flows.
- Must not provide a bypass around AWS Network Firewall.
- Must not permit unrestricted public access.

### `lc-dev-management`

Purpose:

- Approved private management paths, if later required.

Status:

- Not authorized by this design.
- Must not be created or used until a separate management-access design
  is approved.

## Traffic Relationships

| Source group | Destination group | Purpose | Default |
|---|---|---|---|
| `lc-dev-public-edge` | `lc-dev-private-app` | Approved application listeners | Deny |
| `lc-dev-public-edge` | `lc-dev-private-workers` | None | Deny |
| `lc-dev-public-edge` | `lc-dev-private-data` | None | Deny |
| `lc-dev-private-app` | `lc-dev-private-workers` | Approved service or queue paths | Deny |
| `lc-dev-private-app` | `lc-dev-private-data` | Approved data ports | Deny |
| `lc-dev-private-workers` | `lc-dev-private-data` | Approved data ports | Deny |
| `lc-dev-private-app` | `lc-dev-vpc-endpoints` | Approved AWS service access | Deny |
| `lc-dev-private-workers` | `lc-dev-vpc-endpoints` | Approved AWS service access | Deny |
| `lc-dev-private-data` | `lc-dev-vpc-endpoints` | Explicitly approved only | Deny |

## Port and Protocol Rules

Security-group rules must specify:

- Protocol.
- Destination port or port range.
- Source security group or approved CIDR.
- Destination security group or service.
- Business purpose.
- Workload owner.
- Review date.

Broad rules such as `0.0.0.0/0` must not be used for private workload
inbound access.

## Stateful Behavior

Security groups are stateful. Return traffic for an approved connection
is allowed automatically by the stateful security-group behavior, subject
to the other network controls.

This does not remove the need to configure compatible network ACLs and
firewall policies.

## Outbound Rules

Outbound rules must be limited according to workload need.

Preferred controls:

- Private endpoint security groups.
- Approved internal security-group references.
- Approved destination prefix lists.
- Approved firewall-inspected egress.
- Explicit port and protocol restrictions.

Unrestricted outbound rules are not accepted as the final production
security posture for private workloads.

## Security Group Governance

Every security-group rule must have:

- A unique rule purpose.
- A service owner.
- A source and destination rationale.
- A lifecycle or review date.
- An associated architecture or implementation reference.
- Evidence of Terraform review.

Unused rules must be removed through a reviewed change.

## Environment Isolation

DEVELOPMENT security groups must remain isolated from:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.
- Disaster recovery in us-east-1.
- Future expansion in af-south-1.

Security-group IDs must not be referenced across isolated environments
without an approved connectivity architecture.

## Relationship to Other Controls

Security groups operate together with:

- Route tables.
- VPC endpoints.
- NAT Gateways.
- AWS Network Firewall.
- Network ACLs.
- IAM policies.
- Application authentication and authorization.
- VPC Flow Logs.

A security-group rule must never be interpreted as application
authorization.

## Terraform Boundary

- Existing Terraform backend and provider contracts are preserved.
- No security group is created by this document.
- No security-group rule is created.
- No workload is attached to a security group.
- No route is changed.
- Terraform apply is not authorized by this document.

## Phase Dependencies

- Network Access Control Policies: Phase 6.1.6
- Internal Service Communication: Phase 6.1.7
- External Service Connectivity: Phase 6.1.8
- Network Flow Logging: Phase 6.1.9
- Connectivity Certification: Phase 6.1.10

## Deployment Status

No security group, security-group rule, workload association or other
AWS access-control resource was created by this document.