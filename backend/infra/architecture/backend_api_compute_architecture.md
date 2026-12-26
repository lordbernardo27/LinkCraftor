# LinkCraftor Backend API Compute Architecture

## Phase

8.1.2 — Backend API Compute

## Status

DESIGN BASELINE — Not deployed

## Environment Binding

- Provider: AWS
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1
- Dedicated VPC CIDR: 10.10.0.0/16
- Compute service: Amazon ECS on AWS Fargate
- Application tier: Private application subnets
- Public edge: Amazon CloudFront
- Domain: linkcraftor.com

## Purpose

Backend API compute provides the server-side application execution layer
for LinkCraftor.

The backend API handles:

- User and workspace requests.
- Authentication integration.
- Authorization enforcement.
- Document and website operations.
- Linking workflows.
- Runtime coordination.
- API responses.
- Interaction with approved databases, queues and internal services.

## Selected Compute Model

The baseline compute model is Amazon ECS on AWS Fargate.

Fargate is selected because it provides:

- Managed container execution.
- No customer-managed EC2 hosts.
- Task-level resource allocation.
- Private subnet deployment.
- Independent service scaling.
- Environment-specific task definitions.
- Integration with IAM roles for tasks.
- Integration with CloudWatch logging and monitoring.

The backend API must not run directly on developer workstations or public
EC2 instances in the production architecture.

## Network Placement

Backend API tasks must be deployed in the private application subnets:

- 10.10.16.0/20 in eu-west-1a.
- 10.10.32.0/20 in eu-west-1b.
- 10.10.48.0/20 in eu-west-1c.

API tasks must:

- Receive no public IPv4 address by default.
- Remain distributed across multiple Availability Zones.
- Use private IP addressing.
- Use approved security groups.
- Use approved private service endpoints.
- Use controlled outbound connectivity.
- Avoid direct public Internet Gateway routing.

## Public Request Path

The intended public API path is:

1. Client.
2. Route 53 public DNS.
3. Amazon CloudFront.
4. AWS WAF.
5. Approved regional API entry point.
6. Backend API service on ECS Fargate.
7. Authorized internal services and data stores.

The backend API task must not be a direct public Internet entry point.

The regional load-balancing and traffic-management design is addressed in
Phase 13.

## Internal Request Path

Internal requests may use:

- Private DNS.
- Approved internal load balancing.
- Security-group references.
- AWS Cloud Map where dynamic discovery is required.
- Authorized service identities.
- Explicit ports and protocols.

Internal service communication must not rely on public DNS or public IP
addresses.

## Container Requirements

Each API deployment must use:

- An immutable container image.
- A versioned task definition.
- A defined CPU allocation.
- A defined memory allocation.
- A non-root container user where supported.
- Read-only filesystem where compatible.
- Explicit environment configuration.
- No embedded secrets.
- Health checks.
- Graceful shutdown behavior.
- Structured application logging.
- Resource limits.
- A documented image source.

Container images and artifact promotion are addressed in Phase 9.

## API Service Boundaries

The backend API service must remain separate from:

- Universal runtime services.
- Pipeline workers.
- Scheduled jobs.
- Background processors.
- Databases.
- Internal orchestration services.
- Management services.

Separate ECS services or task definitions must be used when different
scaling, security, lifecycle or deployment requirements exist.

## IAM and Workload Identity

Each ECS task must use a dedicated task role with least-privilege access.

Task permissions must be limited to approved capabilities, including where
required:

- Database access.
- Queue access.
- Object storage access.
- Secrets retrieval.
- Key-management operations.
- Logging.
- Service-to-service calls.

Long-term AWS access keys must not be placed in:

- Container images.
- Source code.
- Environment files.
- Task definitions.
- Frontend assets.
- Application logs.

## API Security

The backend API must enforce:

- Authentication.
- Tenant authorization.
- Workspace authorization.
- Request validation.
- Rate limiting.
- Payload-size limits.
- Safe error responses.
- Input sanitization.
- Audit logging where required.
- Service identity validation.
- Protection against unauthorized cross-tenant access.

Security groups and network controls do not replace application
authorization.

## Data and Service Access

API tasks may access only approved destinations, including:

- Primary application databases.
- Universal runtime data services.
- Approved queues.
- Approved object-storage endpoints.
- Approved secret-management endpoints.
- Approved internal services.
- Approved external services through controlled egress.

Database access must use private network paths and authorized security-group
relationships.

## Availability

The backend API service must support:

- Deployment across multiple Availability Zones.
- Minimum healthy task capacity.
- Health checks.
- Automatic replacement of unhealthy tasks.
- Graceful connection draining.
- Controlled rolling deployment.
- Failure isolation.
- Recovery from task termination.

A single-task or single-AZ API deployment is not the target architecture.

## Scaling Readiness

The API service must be designed for:

- Horizontal task scaling.
- CPU-based scaling.
- Memory-based scaling.
- Request-based scaling where supported.
- Queue or workload signals where applicable.
- Maximum and minimum task limits.
- Capacity protection.
- Fair resource allocation between tenants.

Scaling configuration must prevent one workload or tenant from exhausting
shared API capacity.

## Observability

The API compute layer must emit:

- Application logs.
- Access logs.
- Error logs.
- Health status.
- CPU metrics.
- Memory metrics.
- Task count.
- Deployment status.
- Request latency.
- Error rates.
- Restart events.
- Container exit reasons.
- Authentication and authorization failures.

Logs must not contain secrets, tokens or unnecessary private customer data.

## Deployment and Recovery

API deployment must support:

1. Build an approved immutable container image.
2. Scan and validate the artifact.
3. Register a versioned task definition.
4. Deploy to the development ECS service.
5. Verify task health.
6. Verify API health endpoints.
7. Verify authentication and authorization.
8. Verify database and service dependencies.
9. Monitor error and latency behavior.
10. Retain a previous verified version for rollback.

Rollback must be possible without rebuilding an unavailable artifact.

## Environment Isolation

Development API compute must remain separate from:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.
- Disaster recovery in us-east-1.
- Future expansion in af-south-1.

Development ECS clusters, services, task definitions, roles, logs and
security groups must not be reused by production.

## Terraform Boundary

- No ECS cluster is created.
- No ECS service is created.
- No Fargate task is launched.
- No task definition is registered.
- No load balancer is created.
- No target group is created.
- No IAM task role is created.
- No security group is created.
- No container image is published.
- No route is changed.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No ECS cluster, ECS service, Fargate task, task definition, load balancer,
target group, IAM role, security group, container image or other backend API
compute resource was created by this document.