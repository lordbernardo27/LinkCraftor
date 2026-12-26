# LinkCraftor Public DNS Architecture

## Phase
7.1.1 — Public DNS Architecture

## Status
DESIGN BASELINE — Not deployed

## Environment

- Provider: AWS
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1
- Region role: primary
- Domain: linkcraftor.com

## Purpose

Public DNS provides authoritative resolution for approved LinkCraftor
public services and directs users to the approved edge infrastructure.

Public DNS must never expose private workload addresses.

## Target DNS Service

- Target AWS service: Amazon Route 53
- Hosted zone type: public hosted zone
- Domain: linkcraftor.com
- DNS delegation: deferred
- Existing registrar and DNS provider configuration: unchanged

Route 53 adoption and DNS delegation require a separate approved
implementation and migration plan.

## Public Hostname Principles

Public hostnames must resolve only to approved public edge components,
such as:

- CloudFront distributions.
- Internet-facing load balancers.
- Approved authentication edge services.
- Other explicitly approved AWS edge services.

Public DNS must not point directly to:

- Private application instances.
- Worker instances.
- Databases.
- Internal runtime services.
- Private IP addresses.
- NAT Gateways.
- Firewall endpoints.

## Known Authentication Hostname

The existing authentication architecture uses:

- auth.linkcraftor.com

Its final public DNS target, certificate association and edge routing
must be verified during the identity and edge implementation phases.

This document does not modify that hostname.

## Future Public Hostnames

Additional public hostnames may be approved for:

- Main LinkCraftor application access.
- Public API access.
- Documentation.
- Customer webhooks.
- Static assets.
- Regional or edge services.

No unapproved hostname is created by this document.

## Record Types

Potential record types include:

- A or AAAA alias records for approved edge services.
- CNAME records where an AWS service requires them.
- TXT records for verification and security controls.
- MX records only where the approved mail architecture requires them.
- CAA records for certificate issuance restrictions.

Record selection must follow the target AWS edge service and certificate
architecture.

## Routing and Regional Readiness

The primary public service region is:

- eu-west-1

The disaster-recovery region is:

- us-east-1, deferred

The future expansion region is:

- af-south-1, deferred

DNS failover or latency-based routing must not be enabled until the
secondary regional infrastructure is operational, tested and approved.

## Health Checks and Failover

Public DNS health checks may be used for approved public edge endpoints.

Health checks must:

- Target the public edge, not private workloads.
- Use the correct protocol and path.
- Verify meaningful service health.
- Avoid routing traffic to an unhealthy endpoint.
- Be monitored and auditable.

No DNS failover record or health check is created by this document.

## TTL and Change Management

DNS records must use documented TTL values appropriate to their purpose.

DNS changes require:

- A reviewed change.
- An identified owner.
- A rollback plan.
- Verification evidence.
- Awareness of DNS propagation behavior.
- No direct manual production changes outside the approved workflow.

## Security Requirements

Public DNS must support:

- Restricted record-management access.
- Auditable changes.
- DNSSEC evaluation where required.
- CAA policy where required.
- Protection against unauthorized zone changes.
- Separation of public and private namespaces.
- No leakage of internal service names or private addresses.

The private namespace remains:

internal.dev.linkcraftor.com

It must not be published in the public DNS zone.

## Relationship to Edge Infrastructure

Public DNS will later connect to:

- Content Delivery Network.
- Static asset delivery.
- Edge TLS termination.
- Web Application Firewall.
- DDoS protection.
- Origin protection.
- Load balancing and traffic management.

Those components are addressed in later Phase 7 steps.

## Terraform Boundary

- No Route 53 hosted zone is created.
- No DNS record is created.
- No delegation is changed.
- No DNSSEC configuration is created.
- No health check is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No public hosted zone, DNS record, delegation, health check, DNSSEC
configuration or other public DNS resource was created by this document.