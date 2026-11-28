# LinkCraftor Shadow API Detection

## Document Control

Architecture: Platform Security Architecture
Phase: 3 - Asset Inventory & Attack-Surface Management
Component: 3.1.15 Shadow API Detection
Version: 1.0.0
Status: Active Security Architecture
Architecture ID: platform-security-architecture

## 1. Purpose

PSA 3.1.15 detects API routes observed outside the application that cannot be
matched to LinkCraftor's authoritative FastAPI runtime route surface.

It is a security reconciliation layer.

It does not replace FastAPI, OpenAPI, or PSA 3.1.6 API Inventory.

## 2. Operational Authority

The FastAPI runtime route table remains the operational authority for
LinkCraftor application routes.

Operational evidence includes:

- app.routes.
- app.router.routes.
- FastAPI OpenAPI metadata where applicable.

PSA 3.1.6 remains the security API inventory and governance projection.

An empty PSA 3.1.6 data store does not mean that every FastAPI route is shadow.

## 3. Canonical Route Identity

3.1.15 must reuse the PSA 3.1.6 route identity contract.

Canonical identity is:

SORTED UPPERCASE METHODS + SPACE + STRIPPED PATH

Examples:

GET /api/health

POST /api/workspace/create_blank

GET,HEAD /openapi.json

3.1.15 must not create a competing route identity standard.

## 4. Runtime Route Scope

Runtime routes with no HTTP methods are not API route identities.

Examples include Starlette Mount objects such as static-file mounts.

Routes with one or more HTTP methods remain part of the runtime API surface.

Framework-provided FastAPI routes such as OpenAPI and documentation routes are
known runtime routes when they are present in app.routes.

## 5. Shadow API Definition

A shadow API is an observed HTTP API route whose canonical route identity does
not exist in the authoritative FastAPI runtime route surface.

Shadow API detection requires observed evidence.

The mere existence of an API inventory record does not create a shadow API.

## 6. Observed Evidence

Observed API evidence may come from future approved sources including:

- API gateway observations.
- edge request inventory.
- reverse-proxy route discovery.
- service-mesh route discovery.
- external attack-surface discovery.
- approved API discovery tooling.

3.1.15 does not implement those external collectors.

## 7. Deterministic Finding Identity

Shadow API findings use:

SEC-SHADOW-API-<DETERMINISTIC-ID>

The deterministic material includes:

- normalized route key.
- observation authority when supplied.

## 8. Finding Status

Supported states are:

- detected.
- confirmed.
- under-review.
- authorized-exception.
- reconciled.
- false-positive.
- retired.

## 9. Fail-Closed Rule

Observed API evidence without a usable path or HTTP method set must not be
classified as shadow.

Incomplete evidence remains incomplete and visible for investigation.

## 10. Method Semantics

HTTP methods are:

- converted to uppercase.
- sorted.
- represented using the same 3.1.6 route_key semantics.

3.1.15 does not silently add or remove HEAD, OPTIONS, GET, POST, PUT, PATCH,
DELETE, or other methods.

This prevents the detector from changing the operational route contract.

## 11. Framework Routes

Framework routes are not automatically shadow.

If /openapi.json, /docs, /docs/oauth2-redirect, /redoc, or another framework
route exists in FastAPI app.routes with the same route identity, it is known.

## 12. Mount Boundary

Routes with no HTTP methods are outside the canonical API-route comparison.

Static mounts and application mounts are not transformed into shadow APIs by
3.1.15.

## 13. Unauthorized API Boundary

Unauthorized does not mean shadow.

An API may be present in FastAPI and be classified unauthorized by PSA 3.1.6.

That remains an API-governance condition rather than evidence that the route is
unknown to the application.

## 14. Deprecated API Boundary

Deprecated does not mean shadow.

A deprecated API may remain intentionally present in FastAPI.

## 15. Duplicate Route Boundary

Duplicate API route handling remains governed by PSA 3.1.6 and the FastAPI
runtime route architecture.

3.1.15 does not rewrite or remove duplicate routes.

## 16. Internet Exposure Boundary

PSA 3.1.13 Internet-Exposed Asset Discovery owns Internet-exposure
classification.

A shadow API is not automatically Internet exposed.

An Internet-exposed API is not automatically shadow.

## 17. Shadow Infrastructure Boundary

PSA 3.1.14 Shadow Infrastructure Detection owns infrastructure-resource
reconciliation.

PSA 3.1.15 owns API-route reconciliation.

## 18. Ownership Boundary

PSA 3.1.16 Asset Ownership Assignment owns authoritative ownership assignment.

## 19. Criticality Boundary

PSA 3.1.17 Asset Criticality Classification owns API criticality.

## 20. Monitoring Boundary

PSA 3.1.18 Attack-Surface Monitoring owns continuous monitoring.

3.1.15 provides deterministic comparison capability.

## 21. Removal Boundary

PSA 3.1.19 Unauthorized Asset Removal owns remediation or removal.

3.1.15 never removes FastAPI routes.

## 22. Certification Boundary

PSA 3.1.20 Asset and Attack-Surface Certification owns final certification.

## 23. Mutation Boundary

3.1.15 must never:

- register new FastAPI routes.
- remove FastAPI routes.
- modify app.routes.
- modify app.router.routes.
- rewrite OpenAPI.
- automatically disable endpoints.

It consumes operational route metadata read-only.

## 24. Current State

The FastAPI application currently provides the operational route authority.

PSA 3.1.6 may contain zero projected records without changing that authority.

Zero shadow findings means no unmatched observed routes have been recorded by
3.1.15.

It does not prove that no shadow APIs exist outside the application.

## 25. Requirements

PSA 3.1.15 must:

- preserve FastAPI as operational route authority.
- preserve PSA 3.1.6 as the security API inventory.
- reuse PSA 3.1.6 route_key semantics.
- normalize methods to sorted uppercase.
- strip surrounding path whitespace.
- skip runtime entries without HTTP methods.
- accept observed API evidence.
- compare observed routes against runtime routes.
- classify matching route identities as known.
- classify unmatched complete route identities as shadow.
- fail closed on incomplete observations.
- create deterministic SEC-SHADOW-API identifiers.
- persist findings.
- never mutate FastAPI.
- never mutate OpenAPI.
- distinguish unauthorized from shadow.
- distinguish deprecated from shadow.
- distinguish Internet exposure from shadow.
- integrate with the Central Architecture Registry.
- preserve 3.1.16 through 3.1.20 boundaries.

## 26. Completion Statement

PSA 3.1.15 establishes deterministic observed-vs-runtime API reconciliation
while preserving FastAPI as LinkCraftor's operational API authority and PSA
3.1.6 as the security inventory projection.
