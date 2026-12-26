# LinkCraftor Artifact Retention Policies

## Phase

9.1.8 — Artifact Retention Policies

## Status

DESIGN BASELINE — Not deployed

## Purpose

Artifact retention preserves the versions required for rollback,
investigation, compliance and recovery while preventing uncontrolled
storage growth.

## Retention Classes

Artifacts must be assigned a retention class:

- Active deployment artifacts.
- Rollback artifacts.
- Security-investigation artifacts.
- Development artifacts.
- Temporary build artifacts.
- Archived release artifacts.

## Retention Requirements

Retention policies must consider:

- Environment.
- Artifact type.
- Release status.
- Rollback needs.
- Security findings.
- Incident holds.
- Regulatory or contractual requirements.
- Storage cost.

## Deletion Protection

An artifact must not be deleted when it is:

- The current deployment version.
- The approved rollback version.
- Under security investigation.
- Under an incident hold.
- Required by an active recovery process.
- Required by an approved retention policy.

## Lifecycle Controls

Lifecycle policies may remove:

- Failed temporary builds.
- Expired development artifacts.
- Superseded unapproved artifacts.
- Expired scan outputs.
- Obsolete non-release packages.

Lifecycle deletion must be auditable and reversible where practical.

## Environment Isolation

Retention policies must remain separate for:

- DEVELOPMENT.
- TESTING.
- STAGING.
- PRODUCTION.
- SANDBOX.
- SIMULATION LAB.

## Terraform Boundary

- No lifecycle policy is created.
- No artifact is deleted.
- No repository is created.
- No storage bucket is created.
- No retention rule is applied.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No artifact, lifecycle policy, repository, storage resource or deletion
operation was created or performed by this document.