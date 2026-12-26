# LinkCraftor Development Firewall Infrastructure

## Phase
6.1.4 — Firewall Infrastructure

## Status
DESIGN BASELINE — Not deployed

## Selected AWS Service

- Provider: AWS
- Selected firewall service: AWS Network Firewall
- Alternative cloud provider: none
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1
- Region role: primary
- Dedicated VPC CIDR: 10.10.0.0/16

AWS Network Firewall is the selected centralized network inspection
service for LinkCraftor. Its deployment is deferred until the approved
Terraform implementation and connectivity plan are completed.

## Purpose

AWS Network Firewall provides centralized inspection and enforcement for
traffic that requires deeper network controls than route tables,
security groups and network ACLs alone.

It is intended to support:

- Controlled outbound internet traffic.
- External destination restrictions.
- Stateful traffic inspection.
- Domain and IP-based policy enforcement.
- Threat detection and blocking.
- Centralized firewall policy management.
- Network security evidence and auditing.

## Firewall Scope

The firewall is part of a layered security model:

1. Route tables determine the permitted network path.
2. VPC endpoints provide private AWS service access.
3. Security groups provide workload-level controls.
4. Network ACLs provide subnet-level guardrails.
5. AWS Network Firewall provides centralized inspection.
6. IAM and application authorization control service actions.
7. Flow logs and monitoring provide evidence.

AWS Network Firewall does not replace any of these controls.

## Availability-Zone Architecture

The target architecture uses firewall endpoints across the three
Availability Zones:

- eu-west-1a
- eu-west-1b
- eu-west-1c

The implementation must avoid relying on a single firewall endpoint for
the entire VPC.

Dedicated firewall subnet placement is required. Exact firewall subnet
CIDRs will be allocated from the reserved DEVELOPMENT address space
through the approved address-management process before provisioning.

No firewall subnet or firewall endpoint is created by this document.

## Inspection Model

The initial target is centralized outbound inspection.

The intended outbound path is:

1. Private application or worker subnet.
2. Private route table.
3. Same-AZ AWS Network Firewall endpoint.
4. Approved egress route.
5. Same-AZ NAT Gateway where internet access is required.
6. Internet Gateway.
7. Approved external destination.

Traffic must not bypass the firewall through an alternate default route.

## Inbound and Public Traffic

Public traffic must enter through the approved Internet Gateway and
public edge architecture.

AWS Network Firewall may inspect public or east-west traffic where the
final edge and routing design requires it. The exact inbound inspection
path must be validated with the load-balancing architecture before
implementation.

The firewall must not be treated as a replacement for:

- Public load balancers.
- TLS termination.
- Web application firewall controls.
- Application authentication.
- Application authorization.
- DDoS protection.

## Firewall Policy

The firewall policy must use a default-deny posture for traffic that is
not explicitly authorized.

Policy categories may include:

- Approved AWS service destinations.
- Approved external API destinations.
- Approved package and dependency registries.
- Approved email and webhook destinations.
- Internal service paths.
- Denied malicious or suspicious destinations.
- Denied unregistered internet destinations.

Every allow rule requires:

- Source segment or workload.
- Destination domain, IP range or service.
- Protocol.
- Port.
- Direction.
- Business purpose.
- Service owner.
- Review or expiry requirement.

## Stateful Inspection

Stateful rules may inspect:

- Source and destination addresses.
- Protocols.
- Ports.
- Domain names where supported.
- Connection state.
- Application traffic patterns.
- Approved Suricata-compatible rules where required.

Rules must be narrowly scoped and must not create unrestricted outbound
internet access.

## TLS Inspection

TLS inspection is not enabled by this design.

TLS inspection requires a separate decision covering:

- Certificate authority management.
- Private key protection.
- Certificate distribution.
- Privacy and data handling.
- Performance impact.
- Workload compatibility.
- Exception handling.

No TLS decryption or certificate interception is authorized by this
document.

## Segment Policy

### Public Ingress

- May receive approved public traffic.
- Must not reach worker or data subnets directly.
- Outbound access is limited to approved edge requirements.

### Private Application

- May reach approved internal services.
- May reach approved AWS endpoints.
- May reach approved external destinations through inspected egress.
- Must not bypass the firewall for internet-bound traffic.

### Private Workers

- May reach approved queues, storage, secrets and runtime services.
- May reach approved external processing services.
- Must not have unrestricted internet access.
- Must not initiate unauthorized destination connections.

### Private Data

- No general internet access by default.
- Private AWS service access only where required.
- Any external egress requires separate approval.
- Direct public access remains prohibited.

## Failure and Bypass Behavior

If the firewall endpoint or policy is unavailable:

- Traffic must fail closed where security requires it.
- Workloads must not silently bypass inspection.
- Operational alerts must be generated.
- Recovery must restore the intended inspected path.
- Emergency bypass requires an explicitly recorded incident decision.

## Logging and Monitoring

The firewall implementation must support:

- Alert logging.
- Flow logging.
- Stateful rule logging.
- Rejected-traffic visibility.
- Policy-change auditing.
- Alert correlation with VPC Flow Logs.
- Monitoring of endpoint health.
- Monitoring of processed traffic volume.
- Detection of unexpected egress patterns.

Detailed log aggregation is addressed in Phase 6.1.9.

## Cost and Performance

The implementation must evaluate:

- Firewall hourly costs.
- Endpoint deployment across three Availability Zones.
- Stateful inspection processing costs.
- NAT Gateway processing costs.
- Rule complexity.
- Latency introduced by inspection.
- High-volume worker traffic.
- Large document-processing traffic.

Private AWS service traffic should use VPC endpoints where appropriate
to reduce unnecessary NAT and firewall processing.

## Environment Isolation

The DEVELOPMENT firewall must remain isolated from:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.
- Disaster recovery in us-east-1.
- Future expansion in af-south-1.

Firewall policies, endpoints and rule groups must not be shared between
isolated environments without an approved architecture.

## Terraform Boundary

- Existing Terraform backend and provider contracts are preserved.
- No AWS Network Firewall resource is added by this document.
- No firewall policy is created.
- No rule group is created.
- No firewall endpoint is created.
- No firewall subnet is created.
- No route is changed.
- Terraform apply is not authorized by this document.

## Phase Dependencies

- Security Group Architecture: Phase 6.1.5
- Network Access Control Policies: Phase 6.1.6
- External Service Connectivity: Phase 6.1.8
- Network Flow Logging: Phase 6.1.9
- Connectivity Certification: Phase 6.1.10

## Deployment Status

AWS Network Firewall is selected as LinkCraftor's firewall service, but
no firewall, policy, rule group, firewall endpoint, subnet, route or
firewall logging resource was created by this document.