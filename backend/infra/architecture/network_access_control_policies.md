# LinkCraftor Development Network Access Control Policies

## Phase
6.1.6 — Network Access Control Policies

## Status
DESIGN BASELINE — Not deployed

## Environment

- Provider: AWS
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Region: eu-west-1
- VPC CIDR: 10.10.0.0/16

## Purpose

Network ACLs provide coarse, stateless subnet-level protection. They
operate with route tables, security groups, AWS Network Firewall, VPC
endpoints and IAM controls.

## Subnet Classes

- Public ingress:
  - 10.10.0.0/24
  - 10.10.1.0/24
  - 10.10.2.0/24
- Private application:
  - 10.10.16.0/20
  - 10.10.32.0/20
  - 10.10.48.0/20
- Private workers:
  - 10.10.64.0/20
  - 10.10.80.0/20
  - 10.10.96.0/20
- Private data:
  - 10.10.112.0/20
  - 10.10.128.0/20
  - 10.10.144.0/20

## Policy Requirements

- Public, application, worker and data subnet classes require separately
  reviewed ACL policies.
- Default-deny is the target final posture.
- Required return traffic must be explicitly considered because ACLs are
  stateless.
- Ephemeral ports, DNS responses, health checks and NAT return traffic
  must be handled correctly.
- Broad unrestricted allow rules are not an acceptable final posture.
- ACLs must not provide unintended cross-tier or cross-environment paths.

## Segment Rules

- Public subnets may receive approved HTTP/HTTPS edge traffic.
- Application subnets may receive approved edge and internal traffic.
- Worker subnets may receive approved application/orchestration traffic.
- Data subnets may receive only approved application and worker ports.
- Public ingress must not reach workers or data directly.
- Private workloads must not receive direct public ingress.

## Environment Isolation

DEVELOPMENT ACLs must remain isolated from TESTING, STAGING,
PRODUCTION, SANDBOX, SIMULATION LAB, us-east-1 disaster recovery and
af-south-1 future expansion.

## Terraform Boundary

No network ACL, ACL rule, subnet association or route is created by this
document. Terraform apply is not authorized.

## Deployment Status

No AWS network access-control resource was created by this document.