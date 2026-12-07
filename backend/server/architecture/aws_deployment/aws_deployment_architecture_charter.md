# LinkCraftor AWS Deployment Architecture Charter

**Architecture:** LinkCraftor AWS Deployment Architecture  
**Phase:** 0.1 — AWS Deployment Architecture Charter  
**Status:** DRAFT — PENDING OWNER APPROVAL  
**Authority:** LinkCraftor Architecture Governance  
**Scope:** Application deployment onto the approved AWS cloud platform

---

## 1. Purpose

The LinkCraftor AWS Deployment Architecture governs how LinkCraftor application
products, services, runtimes, workers, pipelines, operational systems, and
release artifacts are securely and consistently deployed onto the AWS platform
provided by the LinkCraftor Cloud Infrastructure Architecture.

Its purpose is to convert approved LinkCraftor software and architecture into
repeatable, testable, observable, recoverable, and production-ready AWS
deployments.

---

## 2. Core Architectural Principle

The governing relationship is:

Cloud Infrastructure Architecture
    -> builds and governs the AWS platform

AWS Deployment Architecture
    -> deploys and operates LinkCraftor on that platform

The AWS Deployment Architecture MUST consume approved cloud capabilities.

It MUST NOT independently redesign or duplicate infrastructure capabilities
whose authoritative ownership belongs to another LinkCraftor architecture.

---

## 3. AWS Deployment Architecture Owns

The AWS Deployment Architecture owns the deployment and operational binding of:

1. Local LinkCraftor development access to AWS.
2. LinkCraftor application Infrastructure as Code.
3. Application build and deployment artifacts.
4. CI/CD and release automation.
5. LinkCraftor frontend deployment.
6. LinkCraftor backend and API service deployment.
7. Identity and security deployment integration.
8. Universal Data Architecture deployment binding.
9. LinkCraftor persistent-store bindings.
10. Database, cache, and search application bindings.
11. Upload, download, and export deployment.
12. Universal Runtime deployment.
13. Universal Coordination deployment integration.
14. Queue and event deployment.
15. Worker fleet deployment.
16. Connected Domain / Website Knowledge deployment.
17. Linking Target Pipeline deployment.
18. Uploaded Document Pipeline deployment.
19. Fresh Linking Intelligence deployment.
20. LinkCraftor Editor product deployment.
21. Linking for WordPress product deployment.
22. Billing and entitlement deployment.
23. Customer API deployment.
24. Monitoring and Observability deployment integration.
25. Owner Control Tower deployment integration.
26. Team Dashboard / SupportOps deployment.
27. Architecture Registry and Versioning deployment integration.
28. Development, testing, staging, and production application deployments.
29. Product Simulation Lab deployment.
30. Pre-launch performance and resilience certification.
31. Application backup, restore, and launch recovery integration.
32. Production release and rollback.
33. Final AWS deployment certification.

---

## 4. AWS Deployment Architecture Does Not Own

The AWS Deployment Architecture does NOT become the authoritative architecture
for:

1. AWS organization-wide cloud strategy.
2. AWS account and organizational-unit design.
3. Base VPC and subnet architecture.
4. Foundational cloud networking.
5. Base cloud compute platform selection.
6. Foundational storage platform design.
7. Foundational managed database platform design.
8. Organization-wide IAM governance.
9. Foundational cryptographic infrastructure.
10. Cloud-wide backup infrastructure.
11. Cloud-wide disaster recovery architecture.
12. Cloud-wide observability infrastructure.
13. Universal Runtime internal architecture.
14. Universal Coordination internal architecture.
15. Universal Data Architecture internal governance.
16. Identity, Access & Account Security internal architecture.
17. Monitoring & Observability internal architecture.
18. Architecture Registry & Versioning internal architecture.
19. Owner Control Tower product architecture.
20. Team Dashboard / SupportOps product architecture.

Those capabilities are governed by their respective authoritative architectures.

AWS Deployment integrates with and consumes them.

---

## 5. Product Deployment Model

LinkCraftor currently has separate deployable commercial product surfaces that
share common LinkCraftor intelligence and runtime infrastructure.

The deployment architecture MUST preserve this product separation.

### Linking for WordPress

A separately deployable product with its own:

- WordPress plugin package
- authentication
- entitlement
- release lifecycle
- update mechanism
- usage metering
- telemetry
- certification

### LinkCraftor Editor

A separately deployable product with its own:

- web application
- authentication
- entitlement
- usage metering
- release lifecycle
- telemetry
- certification

Shared engines and infrastructure MUST NOT erase commercial product boundaries.

---

## 6. Environment Model

Application deployment MUST support the approved environment progression:

Development
    -> Testing / Integration
    -> Staging
    -> Product Simulation / Certification
    -> Production

Production deployment MUST NOT be treated as the first meaningful integration
environment.

Each environment must consume the environment boundaries established by the
Cloud Infrastructure Architecture.

---

## 7. Deployment Safety Principles

Every production-capable deployment path MUST support, where applicable:

- immutable versioned artifacts
- authenticated deployment identities
- least-privilege workload identities
- environment isolation
- secret-free source code
- automated validation
- health checks
- deployment evidence
- monitoring and tracing
- failure detection
- rollback
- auditability
- architecture registration
- data-store registration
- tenant and workspace isolation
- fail-closed security behavior

---

## 8. No Duplicate Architecture Rule

Before AWS Deployment creates a new infrastructure capability, it MUST determine
whether that capability is already owned by another authoritative LinkCraftor
architecture.

If an authoritative capability already exists:

AWS Deployment MUST integrate with it.

AWS Deployment MUST NOT create a competing implementation merely for deployment
convenience.

Any legitimate exception requires an explicit architectural decision and
recorded justification.

---

## 9. Deployment Evidence Requirement

A deployment is not considered certified merely because resources were created
or code executed successfully.

Certification requires evidence appropriate to the component, including:

- deployed version
- target environment
- configuration
- health state
- security validation
- integration validation
- runtime behavior
- monitoring visibility
- failure behavior
- rollback capability
- architecture registration
- test results

Evidence requirements will be governed in greater detail by Phase 0.12.

---

## 10. Change Governance

Changes to production deployment architecture must be:

1. identifiable,
2. versioned,
3. reviewable,
4. traceable,
5. testable,
6. reversible where technically possible,
7. registered where required,
8. observable after release.

Production deployment changes must follow the production change-control contract
defined later in Phase 0.13.

---

## 11. Owner Authority

The LinkCraftor Owner retains final authority over:

- production launch approval,
- production release approval,
- major deployment architecture changes,
- architectural exceptions,
- emergency production intervention,
- final GO / NO-GO decisions.

---

## 12. Charter Enforcement

All later phases of the LinkCraftor AWS Deployment Architecture MUST conform to
this charter.

Where a later deployment decision conflicts with this charter, one of the
following must occur before proceeding:

1. the deployment decision is changed, or
2. this charter is formally amended and versioned through approved architecture
   governance.

Silent deviation is not permitted.

---

## 13. Phase 0.1 Approval State

Current state:

DRAFT — PENDING OWNER REVIEW AND APPROVAL

Phase 0.1 becomes COMPLETE only after:

- the charter is reviewed,
- required corrections are incorporated,
- the Owner explicitly approves it,
- approval evidence is recorded.

