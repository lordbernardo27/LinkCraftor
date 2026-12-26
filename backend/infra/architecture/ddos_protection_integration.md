# LinkCraftor DDoS Protection Integration

## Phase

7.1.7 — Distributed Denial-of-Service Protection Integration

## Status

DESIGN BASELINE — Not deployed

## Selected AWS Services

- Provider: AWS
- Baseline protection: AWS Shield Standard
- Optional enhanced protection: AWS Shield Advanced
- Edge services: Amazon CloudFront and Amazon Route 53
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary application region: eu-west-1
- CloudFront and Route 53 scope: global
- Domain: linkcraftor.com

## Purpose

DDoS protection reduces the risk that volumetric, protocol-based or
application-layer attacks make LinkCraftor's public services unavailable.

DDoS protection complements:

- Amazon CloudFront.
- Amazon Route 53.
- AWS WAF.
- AWS Network Firewall.
- Security groups.
- Network ACLs.
- TLS termination.
- Application rate limiting.
- Application authentication and authorization.
- Operational monitoring and incident response.

DDoS protection does not replace application security or capacity planning.

## AWS Shield Standard

AWS Shield Standard is the baseline protection for eligible AWS edge
services, including:

- Amazon CloudFront.
- Amazon Route 53.
- Elastic Load Balancing resources.

Shield Standard protection is part of the AWS edge-service baseline and
does not require a separate Shield resource in this design document.

## AWS Shield Advanced

AWS Shield Advanced may be evaluated for:

- Higher-risk public services.
- Critical production APIs.
- High-value customer-facing services.
- Enhanced attack visibility.
- Advanced attack diagnostics.
- Additional response support.
- Protection-cost safeguards where appropriate.

Shield Advanced is not enabled by this document.

A future Shield Advanced decision must consider:

- Production traffic profile.
- Public exposure.
- Business criticality.
- Expected attack impact.
- Cost.
- Operational response capability.
- Required protections for CloudFront, Route 53 and regional origins.

## Protected Public Entry Points

The intended protected public path is:

1. Internet client.
2. Route 53 public DNS.
3. CloudFront distribution.
4. AWS WAF web ACL.
5. Approved regional origin.
6. Private application services.

Potential protected entry components include:

- CloudFront distributions.
- Public Application Load Balancers.
- Route 53 public DNS.
- Approved API edge services.

Private workers, databases and internal services must not be public DDoS
entry points.

## Relationship to AWS WAF

AWS Shield and AWS WAF provide different protections:

- Shield primarily addresses infrastructure and volumetric DDoS events.
- WAF evaluates HTTP and HTTPS requests.
- WAF rate-based rules address application request abuse.
- Application rate limits protect authenticated service operations.
- Shield does not replace WAF rules.
- WAF does not replace Shield protection.

Both controls must be monitored together.

## CloudFront Protection

CloudFront must be used as the preferred public edge for approved
internet-facing services where appropriate.

The implementation must:

- Keep origins protected.
- Prevent direct origin access where required.
- Use AWS WAF integration.
- Use TLS for public traffic.
- Monitor request volume and error behavior.
- Prevent private or authenticated content from being exposed through
  incorrect caching.
- Maintain separate development, staging and production distributions.

## Route 53 Protection

Route 53 public DNS must:

- Remain managed through restricted identities.
- Use auditable change procedures.
- Avoid exposing private service names.
- Point only to approved public edge services.
- Avoid direct records to private workload addresses.
- Maintain controlled failover and health-check behavior.

No DNS failover or regional traffic routing is enabled by this document.

## Origin Protection

DDoS protection must not expose private origins directly.

Origins must use appropriate controls, including:

- Private subnet placement where applicable.
- Security groups.
- AWS Network Firewall.
- Network ACLs.
- Origin access restrictions.
- Trusted edge-to-origin controls.
- TLS between edge and origin.
- Application authentication and authorization.

The public edge must be the approved entry point to LinkCraftor services.

## Monitoring and Alerting

The implementation must monitor:

- CloudFront request volume.
- CloudFront error rates.
- Route 53 health behavior.
- AWS WAF blocked and challenged requests.
- Rate-based rule activity.
- Origin saturation.
- Network traffic anomalies.
- DDoS-related AWS events.
- Shield findings where available.
- Unexpected geographic or source traffic patterns.

Alerts must have:

- An assigned owner.
- A severity level.
- A response procedure.
- Escalation rules.
- Evidence retention requirements.

## Incident Response

A DDoS response must include:

1. Confirm the affected public service.
2. Determine whether the event is volumetric, protocol-based or
   application-layer.
3. Review CloudFront, WAF, Route 53 and origin telemetry.
4. Apply the narrowest approved mitigation.
5. Protect the origin from direct exposure.
6. Preserve service availability for legitimate users.
7. Record the event and actions taken.
8. Review and improve controls after recovery.

Emergency changes must remain auditable and reversible.

## Environment Isolation

Development DDoS protection configuration and monitoring must remain
separate from:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.
- Disaster recovery in us-east-1.
- Future expansion in af-south-1.

Development distributions, origins, WAF policies and alerts must not be
attached to production services.

## Regional Architecture

The primary application region is:

- eu-west-1

Disaster recovery in:

- us-east-1, deferred

Future expansion in:

- af-south-1, deferred

CloudFront and Route 53 are global AWS services, but their origins and
environment-specific controls must follow the approved regional design.

## Cost and Operational Controls

The implementation must evaluate:

- CloudFront request and transfer costs.
- AWS WAF request and rule-processing costs.
- Shield Advanced subscription cost if selected.
- Origin scaling cost.
- Monitoring and logging costs.
- Attack-response operating requirements.

Shield Advanced must not be enabled without an approved cost and
operations decision.

## Terraform Boundary

- No AWS Shield Advanced subscription is enabled.
- No Shield protection resource is created.
- No CloudFront distribution is created.
- No Route 53 record is created.
- No WAF association is created.
- No DDoS alert is created.
- No origin configuration is changed.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

AWS Shield Standard remains the intended baseline for eligible AWS edge
services. Shield Advanced evaluation and all DDoS-related configuration
changes remain deferred.

No AWS Shield Advanced subscription, CloudFront distribution, Route 53
record, WAF association, alert, origin change or other AWS resource was
created by this document.