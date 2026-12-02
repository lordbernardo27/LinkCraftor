# Autonomous Public-Web Crawler

Architecture Version: 3.0
Foundation Status: Documentation Certified and Frozen
Platform: LinkCraftor

## 0.1 Architecture Definition

The Autonomous Public-Web Crawler is a governed,
continuously operating public-web discovery and
acquisition system.

Its purpose is to discover, inspect, revisit and
acquire eligible public webpages for LinkCraftor.

The crawler is not a general-purpose search engine.

Its canonical architectural flow is:

1. Universal Web Seed Registry
2. Seed Eligibility Validation
3. Crawl Policy Evaluation
4. Crawl Frontier
5. Intelligent Crawl Scheduler
6. Crawler Session Coordination
7. Authorized Crawler Worker Execution
8. Safe Web Fetching
9. Web Link Discovery
10. URL Normalization and Deduplication
11. Autonomous Website Expansion
12. Webpage Inspection and Classification
13. Content Acquisition Decision
14. Crawler HTML Acquisition Adapter
15. Enterprise Raw HTML Acquisition Engine
16. Existing Raw HTML Store

Supporting capabilities include:

- Crawl budget management
- Crawler politeness
- Domain lifecycle management
- Page lifecycle management
- Intelligent revisit scheduling
- Content change detection
- Web link intelligence
- Monitoring and observability
- Owner Control Tower governance

Discovery and revisit candidates return to the
appropriate eligibility, policy and scheduling
boundaries before execution.

## 0.2 Architectural Boundaries

The crawler owns governed public-web discovery,
crawl execution, revisit decisions and acquisition
handoff.

The crawler construction boundary ends at the
existing Raw HTML Store handoff.

The crawler must not create a separate downstream
article-processing or semantic-intelligence pipeline.

The Universal Web Seed Registry ends before Seed
Eligibility Validation.

Seed registration does not authorize crawling.

Seed eligibility does not independently authorize
worker execution.

Every outbound network request must satisfy
applicable security, robots.txt, crawl policy,
budget and politeness requirements.

Discovered URLs are candidates, not automatically
authorized crawl targets.

The crawler must not bypass authentication,
access restrictions or website owner opt-outs.

The crawler must reuse existing shared infrastructure
where compatible and certified.

## 0.3 Crawler Responsibilities

The crawler is responsible for:

- Managing registered public-web seeds.
- Evaluating seed eligibility.
- Enforcing public-network safety.
- Enforcing redirect safety.
- Respecting robots.txt.
- Applying crawl policies.
- Managing crawl candidates.
- Prioritizing crawl execution.
- Discovering internal and external links.
- Discovering previously unknown websites.
- Supporting governed recursive exploration.
- Preventing uncontrolled crawl expansion.
- Inspecting and classifying webpages.
- Identifying discovery-only webpages.
- Identifying supported acquisition candidates.
- Recording crawl and discovery provenance.
- Maintaining domain and page crawl history.
- Scheduling automatic revisits.
- Detecting meaningful content changes.
- Detecting removed and unavailable pages.
- Collecting observed web link relationships.
- Handing supported HTML into the existing
  acquisition infrastructure.
- Supporting monitoring and administrative controls.

The crawler must not claim complete internet
coverage or complete backlink coverage.

Crawl limits, revisit intervals and expansion
defaults require separate policy approval.

## 0.4 Acquisition Route Separation

LinkCraftor has three knowledge acquisition routes.

### Route 1: Connected Domain

Connect Domain
-> Site Sources
-> Existing Enterprise Raw HTML Acquisition
-> Existing Raw HTML Store
-> Existing Website Knowledge Pipeline
-> WUC
-> UUCD
-> Universal Article Body Store
-> Universal Semantic Intelligence

### Route 2: Uploaded Document

Document Upload
-> UDUC
-> UUCD
-> Universal Article Body Store
-> Universal Semantic Intelligence

### Route 3: Autonomous Public-Web Crawler

Universal Web Seed Registry
-> Seed Eligibility Validation
-> Governed Crawl Execution
-> Discovery and Page Inspection
-> Supported Content Acquisition Decision
-> Crawler HTML Acquisition Adapter
-> Existing Enterprise Raw HTML Acquisition
-> Existing Raw HTML Store
-> Existing Website Knowledge Pipeline
-> WUC
-> UUCD
-> Universal Article Body Store
-> Universal Semantic Intelligence

The Connected Domain Linking Target Pipeline
remains architecturally separate from the Website
Knowledge acquisition route.

The crawler must not create another Raw HTML Store,
article body store, UUCD implementation or semantic
intelligence pipeline.

## 0.5 Canonical Crawler Contracts

### Existing Contracts

The following production contracts have been
identified in the existing crawler package:

- UniversalWebSeed
- UniversalWebSeedType
- UniversalWebSeedStatus
- SeedProtectionDecision
- SeedEligibilityDecision
- SeedEligibilityReasonCode
- SeedEligibilityEvidence
- SeedEligibilityResult
- CrawlSession
- CrawlSessionStatus
- CrawlSessionStatistics
- CrawlSessionLimits

The Universal Web Seed Registry contracts retain
their previous certification and frozen boundaries.

Eligibility and session contracts exist but must
retain their individual verification status.

Contract existence does not establish complete
functional or production certification.

### Future Contracts

The following contracts must be defined or reused
during their corresponding construction phases:

- Crawl Policy Contract
- Crawl Domain Contract
- Crawl Frontier Entry Contract
- Crawl Scheduling Contract
- Crawl Execution Contract
- Web Fetch Request and Response Contracts
- Link Discovery Contract
- Discovered URL Contract
- Webpage Inspection Contract
- Page Classification Contract
- Crawled Page Contract
- Revisit Decision Contract
- Content Change Contract
- Page Lifecycle Contract
- Web Link Relationship Contract
- HTML Acquisition Handoff Contract

Every contract must have explicit ownership,
validation rules, compatibility requirements,
versioning and failure semantics.

Existing compatible contracts must be reused.

## 0.6 Crawler Identity Model

### Existing Identity Components

Seed identity generation is implemented through:

generate_universal_web_seed_id

Crawler session identity generation is implemented
through:

generate_crawler_session_id

Existing seed and session repositories provide
their respective persistence boundaries.

These identity implementations must be preserved
unless a verified defect requires correction.

### Future Identity Requirements

The crawler must maintain distinct identities for:

- Workspace
- Seed
- Domain
- Canonical URL
- Crawled page
- Crawl session
- Runtime job
- Worker
- Crawl attempt
- Content version
- Link relationship
- Acquisition handoff

Existing platform identity authorities must be
reused where applicable.

The crawler must not introduce competing workspace,
runtime job or worker identity authorities.

Domain identity and URL identity must remain
distinct.

A page identity must remain distinguishable from
its individual crawl attempts and content versions.

Cross-workspace sharing must not bypass data
ownership or access restrictions.

Future identity formats and uniqueness rules
require implementation-stage approval.

## 0.7 Dependency Architecture

### Core Execution Dependencies

Seed Registry
-> Seed Eligibility Validation
-> Crawl Policy Evaluation
-> Crawl Frontier
-> Crawl Scheduler
-> Session Coordination
-> Authorized Worker Execution
-> Safe Web Fetching

### Discovery Dependencies

Safe Web Fetching
-> Link Discovery
-> URL Normalization
-> Duplicate Prevention
-> Candidate Eligibility and Policy Evaluation
-> Crawl Frontier

### Acquisition Dependencies

Safe Web Fetching
-> Webpage Inspection
-> Page Classification
-> Content Acquisition Decision
-> HTML Acquisition Adapter
-> Existing Enterprise Raw HTML Acquisition
-> Existing Raw HTML Store

### Revisit Dependencies

Crawled Page Registry
-> Revisit Intelligence
-> Candidate Eligibility and Policy Evaluation
-> Crawl Frontier
-> Crawl Scheduler
-> Authorized Worker Execution
-> Change Detection
-> Page Lifecycle Update
-> Acquisition Handoff when required

### Cross-Cutting Dependencies

All applicable execution stages depend on:

- Identity and authorization
- Network safety
- Crawl policy enforcement
- Website access restrictions
- Crawl budgets and politeness
- Runtime execution governance
- Coordination governance
- Data ownership and persistence
- Monitoring and observability
- Administrative controls

Security and policy checks must be enforced
before applicable network execution.

Initial robots.txt retrieval requires a separately
governed bootstrap request. It must enforce network
safety, authorization, applicable budgets and
politeness without requiring an already retrieved
robots.txt decision.

Architectural dependencies do not imply that
their production integrations already exist.

## 0.8 Existing Infrastructure Reuse

### Confirmed Crawler Components

Existing seed components:

- seed_models.py
- seed_repository.py
- seed_registration_engine.py
- seed_controls.py
- seed_protection.py

Existing eligibility component:

- seed_eligibility.py

Existing session components:

- session_models.py
- session_repository.py
- session_coordinator.py

These components must be assessed and reused
before replacement or duplicate implementation.

### Shared Platform Infrastructure

The crawler must assess and reuse compatible
LinkCraftor infrastructure, including:

- Existing URL Cleaner
- Enterprise Raw HTML Acquisition Engine
- Existing Raw HTML Store
- Universal Runtime Infrastructure
- Universal Coordination Framework
- Universal Data Architecture
- Identity, Access and Security Architecture
- Architecture Registry and Versioning
- Cloud Infrastructure Architecture
- Monitoring and Observability Architecture
- Owner Control Tower

This list records intended integration targets.

It does not certify that crawler integration with
these systems has already been implemented.

### Reuse Rules

Before constructing a new component:

1. Scan the existing repository.
2. Identify existing compatible implementations.
3. Verify their responsibilities and contracts.
4. Identify missing capabilities.
5. Reuse or extend compatible implementations.
6. Prevent duplicate infrastructure.
7. Record integration requirements.
8. Verify the resulting implementation.

After each construction phase, perform an
Integration Gate Review covering:

- Whether integration is required.
- Which architecture owns the dependency.
- Which contracts govern the integration.
- Whether integration is immediate or deferred.
- Which verification evidence is required.

Deferred integrations must remain explicitly
tracked and must not be represented as completed.

## Existing Implementation Preservation

The previously certified Universal Web Seed
Registry must be preserved.

Existing seed eligibility and crawler session
components must be reused subject to verification.

No existing production component is replaced
by this foundation document.

## Certification Boundary

This document consolidates architectural decisions.

It does not certify production implementation,
network safety, runtime integration, cloud readiness
or live crawler activation.

Phase 0 foundation documentation has been certified.
Production implementation and activation remain subject to separate certification.


## 0.9 Foundation Certification

Certification scope: Architectural documentation
and existing component inventory.

Architecture version: 3.0

Certification timestamp: 2026-12-01T15:57:26.102479+00:00

Foundation review checks: 59/59

Historical foundation checks:

- Phase 0.1-0.4: 11/11
- Phase 0.5-0.8: 49/49

### Outstanding Requirements

- Phase 2.6: Direct network safety and transport verification
- Phase 2.7-2.15: Remaining seed eligibility construction
- Phase 9: Existing crawler session functional verification
- Phases 3-27: Remaining crawler capabilities and acquisition integration
- Phases 28-36: Shared infrastructure and Owner Control Tower integration
- Phases 37-39: Integrated verification, scale and production activation

### Integration Gate Review

Integration required: YES, during later construction.

Immediate production integration required: NO.

The foundation phase establishes architectural
requirements and integration boundaries.

It does not activate workers, submit runtime jobs,
provision cloud resources or authorize live crawling.

Required future integration targets:

- Universal Runtime Infrastructure
- Universal Coordination Framework
- Universal Data Architecture
- Identity, Access and Security Architecture
- Architecture Registry and Versioning
- Cloud Infrastructure Architecture
- Monitoring and Observability
- Owner Control Tower
- Existing HTML acquisition infrastructure

Each integration must be independently implemented,
verified and certified at its governing stage.

All production activation requirements remain
mandatory before live autonomous crawling.


### Freeze Decision

The Phase 0 architectural documentation is frozen
as the governing foundation baseline.

Future changes require documented architectural
review and version control.

This certification does not establish production
readiness, live network safety, operational
integration or enterprise-scale capability.
