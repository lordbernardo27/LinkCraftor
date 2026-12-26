# LinkCraftor Public Load Balancing Architecture

## Phase

13.1.1 — Public Load Balancing

## Status

DESIGN BASELINE — Not deployed

## Selected AWS Service

- Public load balancer: Application Load Balancer
- Public edge: Amazon CloudFront
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1

## Purpose

Public load balancing distributes approved public application traffic to
healthy private backend API targets.

## Public Request Path

1. Client.
2. Route 53.
3. CloudFront.
4. AWS WAF.
5. Public Application Load Balancer.
6. Private ECS services.
7. Authorized databases and internal services.

The backend tasks must not receive direct public traffic.

## Requirements

The public load balancer must:

- Use HTTPS listeners.
- Operate across multiple Availability Zones.
- Forward only to approved private targets.
- Use health checks.
- Integrate with CloudFront and WAF.
- Use restrictive security groups.
- Support controlled listener rules.
- Record access and health evidence.

## Environment Isolation

Development load balancers must remain separate from testing, staging,
production, sandbox and simulation environments.

## Terraform Boundary

- No load balancer is created.
- No listener is created.
- No target group is created.
- No certificate is attached.
- No security group is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No public load balancer, listener, target group, certificate or routing
resource was created by this document.