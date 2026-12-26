# LinkCraftor Registry Access and Recovery Architecture

## Phase

9.1.9 — Registry Access and Recovery

## Status

DESIGN BASELINE — Not deployed

## Purpose

Registry access and recovery ensure that approved deployment artifacts
remain available, protected and recoverable after operational failure.

## Access Controls

Registry access must use:

- Dedicated deployment identities.
- ECS task execution roles.
- Least-privilege IAM.
- Separate push and pull permissions.
- Environment-specific policies.
- Auditable access.
- MFA or approved strong authentication for administrative actions.

## Push and Pull Separation

Build identities may push only to approved repositories.

Runtime identities may pull only the images required by their task
definitions.

Runtime workloads must not receive image-push permissions.

## Recovery Requirements

Recovery planning must address:

- Accidental deletion.
- Repository failure.
- Corrupted metadata.
- Unauthorized changes.
- Credential compromise.
- Regional service disruption.
- Lost promotion evidence.
- Failed lifecycle operations.

## Recovery Evidence

Recovery records must include:

- Repository.
- Artifact or image digest.
- Failure event.
- Detection time.
- Recovery action.
- Restored version.
- Verification result.
- Owner.
- Follow-up action.

## Regional Recovery

Primary artifact storage is designed for eu-west-1.

Disaster recovery in us-east-1 remains deferred and requires a separate
approved cross-region artifact-recovery design.

## Environment Isolation

Development registry access and recovery must remain separate from:

- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.

## Terraform Boundary

- No repository is created.
- No IAM policy is created.
- No recovery resource is created.
- No replication is configured.
- No artifact is restored.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No registry, access policy, recovery configuration, replication setting or
artifact was created or restored by this document.