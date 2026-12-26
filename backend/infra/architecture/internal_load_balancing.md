# LinkCraftor Internal Load Balancing Architecture

## Phase

13.1.2 — Internal Load Balancing

## Status

DESIGN BASELINE — Not deployed

## Selected AWS Service

- Internal load balancer: Internal Application Load Balancer
- Environment: DEVELOPMENT
- Primary region: eu-west-1
- Network tier: Private application and worker subnets

## Purpose

Internal load balancing distributes private service traffic without
exposing internal services to the public Internet.

## Potential Consumers

Internal load balancing may support:

- Backend API services.
- Universal runtime services.
- Internal orchestration.
- Approved worker services.
- Internal control-plane services.
- Private service endpoints.

## Requirements

Internal load balancers must:

- Use private IP addresses.
- Remain inside the dedicated LinkCraftor VPC.
- Use internal DNS.
- Use security-group-controlled access.
- Distribute traffic across Availability Zones.
- Use health checks.
- Avoid public DNS exposure.

## Security

Internal load balancers must not provide access to:

- Databases without explicit authorization.
- Unrelated tenant services.
- Production services from development.
- Public clients.
- Administrative interfaces without approval.

## Terraform Boundary

- No internal load balancer is created.
- No listener is created.
- No target group is created.
- No DNS record is created.
- No security group is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No internal load balancer, listener, target group, DNS record or security
resource was created by this document.