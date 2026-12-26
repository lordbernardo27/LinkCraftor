# LinkCraftor Snapshot Storage Architecture

## Phase

10.1.7 — Snapshot Storage

## Status

DESIGN BASELINE — Not deployed

## Purpose

Snapshots provide point-in-time recovery for supported persistent AWS
resources.

## Potential Snapshot Targets

Snapshot planning may apply to:

- EBS volumes where EC2-based workloads are approved.
- EFS recovery points.
- Managed database storage in Phase 11.
- Other AWS services with approved snapshot support.

The snapshot mechanism must match the source service and recovery need.

## Snapshot Requirements

Every snapshot policy must define:

- Source resource.
- Snapshot frequency.
- Retention.
- Encryption.
- Ownership.
- Naming.
- Recovery region.
- Restoration procedure.
- Validation schedule.
- Deletion protection.

## Recovery

Snapshots must not be considered valid until restoration has been tested
and the restored resource has been verified.

## Environment Isolation

Development snapshots must remain separate from:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.
- Disaster recovery in us-east-1.
- Future expansion in af-south-1.

## Terraform Boundary

- No EBS volume is created.
- No snapshot is created.
- No snapshot policy is created.
- No recovery is performed.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No volume, snapshot, recovery point, policy or snapshot resource was
created by this document.