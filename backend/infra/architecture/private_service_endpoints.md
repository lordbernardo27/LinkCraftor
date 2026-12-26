# LinkCraftor Development Private Service Endpoints

## Phase
5.1.8 — Private Service Endpoints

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

## Purpose

VPC endpoints provide private connectivity from LinkCraftor workloads
to supported AWS services without requiring public internet routing for
that service traffic.

Endpoints must be added only when a confirmed workload dependency exists.

## Endpoint Categories

### Gateway Endpoints

Gateway endpoints are the preferred private access method for supported
AWS services where available.

Potential gateway endpoints:

- Amazon S3
- Amazon DynamoDB

Gateway endpoints are associated with the approved private route tables
for application, worker and data tiers where required.

No gateway endpoint is created by this document.

### Interface Endpoints

Interface endpoints may be required for AWS services that do not use
gateway endpoints.

Potential interface endpoint services include:

- Amazon Elastic Container Registry API
- Amazon Elastic Container Registry Docker
- AWS Security Token Service
- Amazon CloudWatch Logs
- AWS Secrets Manager
- AWS Key Management Service
- AWS Systems Manager
- Amazon Simple Queue Service
- Amazon Simple Notification Service
- Amazon EventBridge
- AWS X-Ray, if later required by runtime observability

The final endpoint list must be based on verified application and
infrastructure dependencies rather than being provisioned speculatively.

No interface endpoint is created by this document.

## Placement

Interface endpoint network interfaces should be placed across the
approved private subnet architecture.

Preferred placement:

- Private application subnet in eu-west-1a.
- Private application subnet in eu-west-1b.
- Private application subnet in eu-west-1c.

Additional worker-subnet placement may be required if endpoint traffic
or security boundaries require dedicated placement.

Interface endpoints must not be placed in public subnets unless a
separate approved exception exists.

## Private DNS

Private DNS should be enabled for approved interface endpoints where
supported.

Requirements:

- AWS service names resolve to private endpoint addresses inside the VPC.
- Public service routing is not used when private endpoint resolution is
  available.
- Endpoint DNS names must not be exposed as public LinkCraftor service
  names.
- Private hosted-zone behavior must remain compatible with the internal
  DNS design in Phase 5.1.7.

## Endpoint Security

Endpoint access must be restricted by:

- Endpoint security groups.
- Source security groups from authorized private workloads.
- Endpoint policies where supported.
- IAM permissions.
- Service-specific authorization.
- Network and identity audit controls.

Endpoint access must not be granted to the public ingress tier unless
the dependency is explicitly approved.

## Endpoint Policy Principles

Endpoint policies should:

- Permit only required AWS actions.
- Restrict access to approved LinkCraftor resources where supported.
- Prevent unrelated workloads from using the endpoint.
- Avoid wildcard resource permissions where service policy support allows.
- Be reviewed when a new workload consumes the endpoint.

## Workload Access

Private application and worker services may use approved endpoints for:

- Object storage access.
- Queue and event operations.
- Container image retrieval.
- Secret retrieval.
- Key-management operations.
- Logging and monitoring delivery.
- Secure management operations.

Endpoint access does not replace IAM authorization and does not grant
permission to the underlying AWS service.

## Availability and Cost

- Critical interface endpoints should be available across the required
  Availability Zones.
- Endpoint deployment must balance resilience, traffic patterns and
  operating cost.
- Gateway endpoints should be preferred when technically appropriate.
- Low-use interface endpoints require a documented justification.
- Endpoint failures must be observable.

## Egress Relationship

Private endpoints reduce the need for internet egress to supported AWS
services. They do not automatically provide general internet access.

General outbound internet access, including NAT Gateway design, remains
subject to the private routing and security design.

## Endpoint Inventory Requirements

Every provisioned endpoint must record:

- Endpoint ID.
- Endpoint type.
- AWS service name.
- Region.
- VPC.
- Associated route tables or subnets.
- Security groups.
- Endpoint policy.
- Private DNS status.
- Owning workload or platform capability.
- Deployment and verification evidence.

## Terraform Boundary

- Existing Terraform backend and provider contracts are preserved.
- No VPC endpoint is created by this document.
- No endpoint security group is created.
- No endpoint policy is applied.
- No route table association is changed.
- Terraform apply is not authorized by this document.

## Phase Dependencies

- Network isolation and segmentation: Phase 5.1.9
- Networking certification: Phase 5.1.10
- Future compute and workload phases must identify their endpoint
  dependencies before endpoint provisioning.

## Deployment Status

No gateway endpoint, interface endpoint, endpoint network interface,
private DNS association, endpoint policy or endpoint security group was
created by this document.