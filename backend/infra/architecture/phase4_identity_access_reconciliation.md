# LinkCraftor Phase 4 Cloud Identity and Access Reconciliation

## Phase

4.1.10 — Cloud Identity Certification

## Certification Status

DESIGN CERTIFIED — DEPLOYMENT DEFERRED

## Reconciled Components

- 4.1.1 Cloud Administrative Identity Model.
- 4.1.2 Identity and Access Management Roles.
- 4.1.3 Least-Privilege Access Policies.
- 4.1.4 Service Accounts and Service Identities.
- 4.1.5 Workload Identity Architecture.
- 4.1.6 Temporary Credential Management.
- 4.1.7 Privileged Access Management.
- 4.1.8 Cross-Environment Access Restrictions.
- 4.1.9 Emergency Access Procedures.
- 4.1.10 Cloud Identity Certification.

## Administrative Identity Model

- Human administrative access uses federated AWS IAM Identity Center access.
- Long-lived IAM user credentials are not the normal administrative path.
- Administrative access is environment-specific.
- Administrative permissions require the minimum approved permission set.
- Administrator activity must remain auditable.

## IAM Roles and Workload Identity

- Workloads use IAM roles rather than embedded access keys.
- Service accounts and service identities are environment-specific.
- Runtime roles are separated from deployment roles.
- Read-only, operator, security and deployment responsibilities remain separate.
- Workload roles must not be reused across environments.
- Temporary STS credentials are preferred for workload and operator access.

## Privileged Access Management

- Privileged access requires explicit authorization.
- Break-glass access is restricted, monitored and reviewed.
- Emergency credentials must not be stored in source code.
- Emergency use requires an incident or change reference.
- Privileged access is revoked or reviewed after the emergency ends.

## Cross-Environment Restrictions

- Development identities must not administer production by default.
- Testing, staging and production roles remain separately scoped.
- Cross-account assumption requires explicit trust and authorization.
- Cross-environment access is denied unless separately approved.
- Production access requires a distinct approval boundary.

## Emergency Access Procedures

Emergency access must include:

1. Confirm the incident.
2. Obtain the required authorization.
3. Use the approved break-glass identity.
4. Record every action.
5. Revoke or suspend emergency access after use.
6. Review the event and rotate affected credentials if required.

## Regional Contract

- Provider: AWS.
- Primary region: eu-west-1.
- Disaster recovery region: us-east-1, deferred.
- Future expansion region: af-south-1, deferred.

## Boundary

- AWS changes: NONE.
- Terraform changes: NONE.
- Terraform apply is not authorized.
- No IAM role, policy, permission set or break-glass identity was created.
- Deployment remains deferred.