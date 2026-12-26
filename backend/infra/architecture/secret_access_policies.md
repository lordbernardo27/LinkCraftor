# LinkCraftor Secret Access Policies Architecture

## Phase

12.1.3 — Secret Access Policies

## Status

DESIGN BASELINE — Not deployed

## Purpose

Secret access policies ensure that only authorized workloads and operators
can retrieve or manage sensitive values.

## Policy Principles

Policies must use:

- Least privilege.
- Explicit secret references.
- Dedicated workload identities.
- Environment restrictions.
- Service ownership.
- Denial by default.
- Auditable access.

## Workload Access

ECS tasks may retrieve only the secrets required by their task role.

Frontend workloads must not retrieve backend or infrastructure secrets.

Workers must not retrieve unrelated application or administrative secrets.

## Administrative Access

Administrative secret access must require:

- Authorized identity.
- Strong authentication.
- Approved purpose.
- Audit logging.
- Time-limited access where possible.
- Review after access.

## Monitoring

The implementation must monitor:

- Secret reads.
- Failed access attempts.
- Policy changes.
- Unexpected principals.
- Cross-environment access attempts.
- Secret rotation failures.

## Terraform Boundary

- No IAM policy is created.
- No secret is created.
- No role is created.
- No access is granted.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No secret policy, identity, access grant or monitoring resource was
created by this document.