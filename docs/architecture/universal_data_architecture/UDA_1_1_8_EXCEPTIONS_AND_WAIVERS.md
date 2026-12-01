# UDA 1.1.8 — ARCHITECTURE EXCEPTION & WAIVER PROCEDURES

Document ID: UDA-1.1.8
Architecture: Universal Data Architecture
Phase: 1 — Data Architecture Foundation
Version: 1.0
Status: ACTIVE — POLICY BASELINE

## 1. Purpose

Establish the rules for requesting, reviewing,
approving, monitoring, renewing, revoking,
and closing exceptions to approved UDA requirements.

Exceptions must remain consistent with LinkCraftor's
Architecture Registry and Versioning System (ARVS)
and applicable Security Architecture requirements.

## 2. Existing Governing Authority

UDA 1.1.1 establishes that future LinkCraftor
systems fall under UDA governance unless an
approved architecture exception exists.

UDA 1.1.1 also identifies unregistered or
undocumented persistent stores as architectural
violations unless explicitly exempted.

UDA 1.1.2 prohibits subsystems from silently
departing from approved UDA principles.

UDA 1.1.7 establishes the decision-making
and approval hierarchy.

These provisions remain authoritative.

## 3. Exception Definition

An exception is a formally reviewed and
authorized departure from a specific
UDA architectural requirement.

It must identify the affected requirement,
data assets, systems, duration, risks,
conditions, and approval authority.

An exception does not permanently repeal
the underlying requirement.

## 4. Waiver Definition

A waiver is an explicitly approved relaxation
of a specified requirement within a defined
scope and under documented conditions.

A waiver must not be interpreted as
unlimited permission to disregard UDA rules.

Exceptions and waivers use the same governing
evidence and approval requirements unless
a stricter applicable policy requires otherwise.

## 5. Eligible Circumstances

An exception or waiver may be considered for:

- Temporary legacy-system compatibility
- Approved migration transition periods
- Verified technical limitations
- Recovery or operational continuity needs
- Controlled transitional data storage
- Approved alternative technical approaches
- Documented implementation constraints

Convenience alone is not sufficient justification.

## 6. Non-Waivable Boundaries

A UDA exception cannot independently waive:

- Mandatory security authorization
- Tenant or workspace isolation
- Required protection of sensitive information
- Applicable legal or regulatory obligations
- Runtime execution authorization
- Worker identity or trust requirements
- Mandatory integrity protections
- Required audit preservation
- Prohibition of unauthorized data destruction
- Existing domain-specific activation gates

Where another governance domain controls
a requirement, its own authorized process
must be followed.

UDA approval cannot override that authority.

## 7. Exception Request Contract

Each request must identify:

1. Unique exception identifier
2. Requesting actor and role
3. Applicable UDA requirement
4. Proposed deviation
5. Technical justification
6. Affected systems and components
7. Affected data stores and assets
8. Data classifications
9. Workspace and tenant scope
10. Security and privacy impact
11. Runtime and Coordination impact
12. Producer-consumer impact
13. Integrity and recovery implications
14. Proposed compensating controls
15. Requested effective date
16. Requested expiration date
17. Remediation or migration plan
18. Responsible owner
19. Supporting evidence
20. Required reviewers and approvers

Incomplete requests must not be treated
as approved exceptions.

## 8. Risk Assessment

Every material exception must evaluate:

- Data loss or corruption risk
- Confidentiality and exposure risk
- Data integrity risk
- Tenant isolation risk
- Canonical ownership conflicts
- Recovery and rollback risk
- Operational continuity risk
- Regulatory and retention impact
- Cross-architecture dependencies
- Likelihood and impact of failure

Security-significant changes require
the applicable Security Architecture
and SARB review.

## 9. Compensating Controls

Where appropriate, an exception must identify
controls that reduce the risk introduced
by the deviation.

Examples include:

- Restricted access
- Additional verification
- Enhanced monitoring
- Integrity checks
- Backup and recovery safeguards
- Shortened exception duration
- Explicit operational limitations

Compensating controls must be evaluated
and verified before they are relied upon.

They must not be used to bypass
non-waivable requirements.

## 10. Approval Authority

The LinkCraftor Platform Owner retains
final approval authority where required
by the applicable change policy.

Authorized engineers and architecture
maintainers may propose and assess exceptions.

Technical assessment does not itself
constitute approval.

Security-significant exceptions must undergo
applicable Security Architecture and SARB review.

SARB review does not replace required
Platform Owner approval.

Other affected architecture domains retain
their own mandatory authorization boundaries.

## 11. Exception Lifecycle

The governing lifecycle is:

1. REQUESTED
2. UNDER_REVIEW
3. RISK_ASSESSED
4. APPROVED or REJECTED
5. ACTIVE, only after required authorization
6. MONITORED
7. REMEDIATED, EXPIRED, or REVOKED
8. CLOSED
9. HISTORICALLY_PRESERVED

An approved exception does not automatically
activate a production change.

Implementation and activation must satisfy
all applicable operational authorization gates.

## 12. Duration and Expiration

Exceptions must have a defined effective date
and expiration date.

Indefinite exceptions are not permitted
by this policy baseline.

Expiry must terminate the exception's
authorization to deviate.

Expiry does not authorize automatic deletion,
forced migration, or unsafe interruption
of production systems.

Any resulting noncompliance must be handled
through established operational and
architecture governance.

## 13. Renewal Procedure

Renewal requires:

- Updated justification
- Updated risk assessment
- Evidence of current controls
- Remediation progress
- Revised expiration date
- Applicable security review
- Required approval authority

Renewal is not automatic.

An expired exception must not be treated
as active while renewal is pending.

## 14. Revocation Procedure

An exception may be revoked when:

- Conditions are violated
- Compensating controls fail
- New risks become unacceptable
- The original justification no longer applies
- Required authorization is withdrawn
- A mandatory control is compromised

Revocation must be documented.

Any production response must follow
applicable safety, security, recovery,
and operational change procedures.

## 15. Exception Register

Every governed exception requires a
traceable record containing:

- Exception identifier
- Current lifecycle status
- Affected UDA requirements
- Data assets and systems
- Requestor and responsible owner
- Reviewers and required approvers
- Approval decision and justification
- Risk and compensating controls
- Effective and expiration dates
- Renewal and revocation history
- Remediation status
- Verification evidence
- Audit timestamps
- Closure outcome

Existing ARVS governance and registration
capabilities must be reused where applicable.

This document does not create a second
architecture approval service or claim
that an automated exception register
already exists.

## 16. Automated Data Store Registration

UDA Phase 5.2 will govern automated
store discovery and registration.

A newly discovered noncompliant store
must not automatically receive an exception.

Unregistered stores must be flagged
for investigation and governance review.

Approval of a store exception must remain
separate from automatic discovery.

## 17. Owner Control Tower

The Owner Control Tower may display:

- Pending exception requests
- Approval status
- Active exceptions
- Expiration and renewal deadlines
- Compensating-control status
- Unresolved noncompliance
- Remediation progress
- Revoked or expired exceptions
- Historical decisions

The Control Tower must consume authorized
governance data and respect ARVS,
Security, Runtime, and Coordination controls.

It must not create independent
approval authority.

## 18. Audit and Evidence

Each governed action must record:

- Actor identity
- Actor role
- Action
- Decision or outcome
- Justification
- Date and time
- Supporting evidence

Historical records must be preserved
according to applicable governance
and retention requirements.

Approval must not be inferred from
a document's presence in Git.

## 19. Implementation Boundary

This document establishes an exception
and waiver policy baseline.

It does not implement:

- Automated waiver approvals
- Production exception enforcement
- New access-control mechanisms
- Automatic expiry enforcement
- A competing ARVS registry
- Runtime or Coordination modifications
- Security-control bypasses

Operational implementation and verification
remain responsibilities of their designated
architecture phases.

## 20. Outstanding Verification

The following remain to be verified:

- Existing ARVS exception lifecycle support
- Actual approval workflow enforcement
- Exception-record persistence ownership
- Security review integration
- Automated expiration handling
- Compensating-control monitoring
- Owner Control Tower integration
- Cross-architecture exception reconciliation

These are tracked for later implementation
and must not be represented as operationally
certified during Phase 1.

## 21. Certification Requirements

UDA 1.1.8 policy-baseline certification requires:

- Existing UDA exception provisions preserved
- Exception and waiver definitions established
- Eligible circumstances documented
- Non-waivable boundaries established
- Request evidence contract defined
- Risk assessment requirements defined
- Compensating controls governed
- Owner approval authority preserved
- Security and domain reviews preserved
- Exception lifecycle documented
- Expiration and renewal rules defined
- Revocation procedure defined
- Exception register requirements documented
- Phase 5.2 integration documented
- Owner Control Tower boundary established
- Audit evidence requirements defined
- Implementation limitations recorded
- No production system modified
- Governing document verified and staged in Git

## 22. Governing Statement

No LinkCraftor subsystem may silently bypass
an approved Universal Data Architecture rule.

Exceptions and waivers must be explicit,
justified, risk-assessed, authorized,
time-bounded, monitored, and auditable.

No UDA exception may override mandatory
security or operational authorization.
