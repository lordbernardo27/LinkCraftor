# LinkCraftor Development Controlled Outbound Connectivity

## Phase
6.1.3 — Controlled Outbound Connectivity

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

Controlled outbound connectivity ensures that LinkCraftor workloads can
reach approved external destinations without receiving unrestricted
internet access.

Outbound connectivity is granted by documented need, not by default.

## Outbound Path Preference

LinkCraftor uses the following order of preference:

1. Private VPC endpoint for supported AWS services.
2. Private internal service communication.
3. Controlled NAT Gateway egress for approved external destinations.
4. Firewall-inspected egress where required.
5. Deny all other outbound paths.

Direct Internet Gateway routing from private application, worker or data
subnets is prohibited.

## Workload Egress Classes

### Class A — Private AWS Service Access

Preferred path:

- VPC gateway endpoint.
- VPC interface endpoint.

Potential services include:

- Amazon S3.
- Amazon DynamoDB.
- Amazon SQS.
- Amazon SNS.
- Amazon EventBridge.
- AWS Secrets Manager.
- AWS Key Management Service.
- Amazon CloudWatch Logs.
- Amazon Elastic Container Registry.
- AWS Security Token Service.

Access remains subject to IAM, endpoint policies and security groups.

### Class B — Approved External Service Access

Potential examples include:

- Approved third-party APIs.
- Payment services.
- Email delivery services.
- Customer-authorized integrations.
- Webhook destinations.
- Package or dependency registries where required.

Class B traffic must use controlled NAT or another approved egress
path and requires a registered destination, purpose, owner and port.

### Class C — Internal Service Access

Traffic between LinkCraftor services must remain inside the VPC whenever
possible.

Examples:

- API to orchestration service.
- API to queue.
- Worker to queue.
- Worker to database.
- Runtime to internal control services.

Internal traffic must use private addresses, internal DNS, security
groups and service authorization.

### Class D — Prohibited or Unregistered Destinations

The following are denied by default:

- Unknown internet destinations.
- Unregistered external services.
- Arbitrary IP addresses.
- Unapproved software repositories.
- Public databases.
- Direct access to private workloads from the internet.
- Any destination that bypasses approved identity or security controls.

## Tier Egress Rules

### Public Ingress Tier

Public ingress components may receive approved public traffic.

Outbound access must be limited to:

- Required health and control operations.
- Approved backend targets.
- Approved monitoring or certificate services.

Public ingress components must not be used as general-purpose internet
proxies for private workloads.

### Private Application Tier

Private application services may use:

- Private AWS service endpoints.
- Internal LinkCraftor services.
- NAT Gateway for documented external API calls.
- Approved monitoring and operational destinations.

Application egress must be limited to the minimum required protocol,
port and destination.

### Private Worker Tier

Private workers may use:

- Private AWS service endpoints.
- Queue and event services.
- Object storage through private endpoints.
- Approved package or dependency destinations.
- Approved external APIs.
- NAT Gateway for documented external processing dependencies.

Workers must not have unrestricted internet access.

### Private Data Tier

Private data services have no general internet egress by default.

Permitted outbound access may include:

- Required AWS management or backup services through private endpoints.
- Approved replication or recovery destinations.
- Explicitly approved security and operational services.

Any direct NAT Gateway use by the data tier requires a separate
justification and approval.

## Destination Registration

Every approved external destination must record:

- Destination name.
- DNS name or IP range.
- Service owner.
- LinkCraftor workload owner.
- Business purpose.
- Protocol.
- Destination port.
- Expected traffic direction.
- Data classification.
- Authentication method.
- Monitoring requirement.
- Review and expiry date.

Unregistered destinations must not be reachable from private workloads.

## DNS and Destination Controls

Outbound DNS must:

- Resolve through approved VPC DNS infrastructure.
- Support internal service discovery.
- Prevent private names from being publicly exposed.
- Be observable where required.
- Avoid bypass through hard-coded unauthorized resolvers.

DNS resolution does not itself authorize a connection. Network and
identity controls remain required.

## Security Control Layers

Controlled egress must be enforced through multiple layers:

- Route tables.
- VPC endpoints.
- NAT Gateway routing.
- Security groups.
- Network ACLs.
- AWS Network Firewall where approved.
- IAM policies.
- Endpoint policies.
- Application-level authorization.
- Flow logs and operational monitoring.

No single control is treated as sufficient for all outbound traffic.

## Failure Behavior

When a destination is unavailable or unapproved:

- The connection must fail closed.
- The workload must receive a clear operational error.
- The failure must be observable.
- The workload must not silently switch to an unrestricted route.
- Retry behavior must use bounded backoff.
- Repeated failures must not create uncontrolled traffic volume.

## Abuse Prevention

Outbound controls must reduce the risk of:

- Data exfiltration.
- Malware communication.
- Command-and-control traffic.
- Unauthorized package downloads.
- Credential theft.
- Cryptomining traffic.
- Excessive NAT cost.
- Accidental access to public data services.

## Cost Controls

The implementation must:

- Prefer gateway and interface endpoints for supported AWS traffic.
- Avoid routing high-volume AWS traffic through NAT.
- Monitor NAT bytes processed.
- Identify workloads generating unexpected egress.
- Apply environment and service cost tags.
- Review unused egress paths.

## Environment Isolation

DEVELOPMENT outbound policies must remain separate from:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.
- Disaster recovery in us-east-1.
- Future expansion in af-south-1.

No shared egress policy, NAT Gateway, firewall rule or route may
accidentally provide cross-environment access.

## Terraform Boundary

- Existing Terraform backend and provider contracts are preserved.
- No route is created by this document.
- No NAT Gateway is created.
- No security group is created.
- No network ACL is created.
- No firewall policy is created.
- No endpoint policy is applied.
- Terraform apply is not authorized by this document.

## Phase Dependencies

- Firewall Infrastructure: Phase 6.1.4
- Security Group Architecture: Phase 6.1.5
- Network Access Control Policies: Phase 6.1.6
- External Service Connectivity: Phase 6.1.8
- Network Flow Logging: Phase 6.1.9
- Connectivity Certification: Phase 6.1.10

## Deployment Status

No egress route, allowlist, firewall rule, security group, network ACL,
NAT Gateway, endpoint policy or other outbound connectivity resource was
created by this document.