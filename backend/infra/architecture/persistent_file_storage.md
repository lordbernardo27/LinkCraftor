# LinkCraftor Persistent File Storage Architecture

## Phase

10.1.2 — Persistent File Storage

## Status

DESIGN BASELINE — Not deployed

## Selected AWS Service

- Amazon Elastic File System
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Primary region: eu-west-1

## Purpose

Amazon EFS provides shared persistent file storage for approved services
that require filesystem semantics across multiple compute tasks.

## Approved Uses

Potential uses include:

- Shared runtime files.
- Temporary shared processing state where explicitly required.
- Application-managed shared files.
- Service-level persistent working directories.

Customer documents and authoritative application data should use approved
object or database storage rather than relying on an arbitrary filesystem.

## Network Placement

EFS mount targets must be deployed only in approved private subnets and
Availability Zones.

Access must be restricted by:

- Security groups.
- IAM authorization where supported.
- Environment-specific file systems.
- Private network paths.
- Explicit mount targets.

## Performance and Security

The design must define:

- Throughput mode.
- Performance mode.
- Encryption at rest.
- Encryption in transit.
- Access points where required.
- POSIX ownership and permissions.
- Backup policy.
- Lifecycle policy.

## Terraform Boundary

- No EFS file system is created.
- No mount target is created.
- No access point is created.
- No security group is created.
- No backup is configured.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No EFS file system, mount target, access point or storage resource was
created by this document.