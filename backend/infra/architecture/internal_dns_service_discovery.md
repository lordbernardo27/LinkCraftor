# LinkCraftor Development Internal DNS and Service Discovery

## Phase
5.1.7 — Internal DNS and Service Discovery

## Status
DESIGN BASELINE — Not deployed

## Environment Binding

- Environment: DEVELOPMENT
- AWS account: 569539927870
- Region: eu-west-1
- Region role: primary
- VPC CIDR: 10.10.0.0/16
- Private DNS namespace: internal.dev.linkcraftor.com

## DNS Foundation

The DEVELOPMENT VPC will use AWS-native VPC DNS.

Required VPC DNS attributes:

- EnableDnsSupport: true
- EnableDnsHostnames: true
- AmazonProvidedDNS: enabled
- VPC resolver available through the VPC resolver address

AmazonProvidedDNS provides resolution for AWS resource names and
supports private DNS resolution inside the VPC.

## Private DNS Namespace

The reserved private namespace is:

internal.dev.linkcraftor.com

This namespace is intended for private service names only and must not
be publicly resolvable.

Proposed private service names include:

- api.internal.dev.linkcraftor.com
- runtime.internal.dev.linkcraftor.com
- workers.internal.dev.linkcraftor.com
- orchestration.internal.dev.linkcraftor.com
- data.internal.dev.linkcraftor.com
- control.internal.dev.linkcraftor.com

These names are design reservations. No DNS records or hosted zone are
created by this document.

## Private Route 53 Hosted Zone

A Route 53 private hosted zone may be associated with the DEVELOPMENT
VPC for environment-specific internal records.

Requirements:

- The hosted zone must be private.
- It must be associated only with authorized DEVELOPMENT VPCs.
- It must not expose private records through public DNS.
- Record ownership must be documented.
- Changes must be managed through reviewed infrastructure code.
- Cross-environment hosted-zone association is denied by default.

The private hosted zone is not provisioned by this document.

## Service Discovery

AWS Cloud Map is the designated service-discovery mechanism for dynamic
internal services when service registration is required.

Potential Cloud Map namespace:

- internal.dev.linkcraftor.com

Potential service registrations:

- api
- runtime
- workers
- orchestration
- control

Service discovery records must include:

- Service name.
- Environment.
- Region.
- Availability Zone where applicable.
- Private IP or private load-balancer target.
- Health status.
- Owning service identity.
- Registration timestamp or lifecycle metadata.

Cloud Map deployment is not performed by this document.

## Static and Dynamic Resolution

Static DNS records may be used for:

- Stable internal load balancer names.
- Stable managed service endpoints.
- Administrative internal aliases.
- Environment-level service aliases.

Dynamic service discovery may be used for:

- Short-lived worker services.
- Horizontally scaled runtime services.
- Ephemeral processing components.
- Internal services registered and deregistered by an orchestrator.

Dynamic registration must include health checks or equivalent service
readiness validation before consumers use the endpoint.

## Traffic and Security Boundaries

- Private DNS names resolve only within authorized private networks.
- Public clients must not resolve private service names.
- DNS resolution does not grant network access.
- Security groups remain the primary workload traffic boundary.
- Service identities and authorization remain required.
- Data-tier names must not be exposed to public ingress components.
- DNS records must not bypass application authorization.

## Cross-Environment DNS

Development DNS must remain separate from:

- Testing.
- Staging.
- Production.
- Sandbox.
- Simulation Lab.
- Disaster recovery.
- Future regional environments.

Cross-environment DNS forwarding or hosted-zone association requires a
separate approved design.

## Cross-Region and Hybrid DNS

The following are not enabled by this design:

- Route 53 Resolver inbound endpoints.
- Route 53 Resolver outbound endpoints.
- Resolver forwarding rules.
- Cross-region private hosted-zone associations.
- VPN DNS integration.
- Direct Connect DNS integration.
- On-premises DNS forwarding.

These capabilities may be evaluated when cross-region disaster recovery
or hybrid connectivity is implemented.

## Operational Requirements

Internal DNS and service discovery must provide:

- Deterministic environment naming.
- Health-aware service resolution where dynamic discovery is used.
- Auditable record ownership.
- Safe registration and deregistration.
- Protection against stale service records.
- Clear separation between discovery and authorization.
- Monitoring and failure visibility.

## Terraform Boundary

- Existing Terraform backend and provider contracts are preserved.
- No Route 53 hosted zone is created by this document.
- No Route 53 record is created by this document.
- No Cloud Map namespace or service is created by this document.
- No Resolver endpoint or forwarding rule is created.
- Terraform apply is not authorized by this document.

## Phase Dependencies

- Private service endpoints: Phase 5.1.8
- Network isolation and segmentation: Phase 5.1.9
- Networking certification: Phase 5.1.10
- Future compute and service deployment phases must consume the
  approved private naming and discovery contracts.

## Deployment Status

No Route 53 hosted zone, DNS record, Cloud Map namespace, Cloud Map
service, Resolver endpoint or DNS forwarding rule was created by this
document.