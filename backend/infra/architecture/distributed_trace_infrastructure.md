# LinkCraftor Distributed Trace Infrastructure Architecture

## Phase

17.1.3 — Distributed Trace Infrastructure

## Status

DESIGN BASELINE — Not deployed

## Selected AWS Service

- AWS X-Ray where approved.
- Amazon CloudWatch service telemetry.

## Purpose

Distributed tracing connects a request or job across API, runtime, worker,
database and external-service boundaries.

## Trace Requirements

Trace data should capture:

- Trace identifier.
- Request or job identifier.
- Service name.
- Environment.
- Start and end times.
- Latency.
- Error state.
- Dependency calls.
- Retry behavior.
- Tenant context only where authorized.

## Privacy

Trace data must not contain:

- Secret values.
- Authentication tokens.
- Private keys.
- Full customer documents.
- Unnecessary personal information.

## Sampling

Sampling must balance:

- Investigation value.
- Cost.
- Performance.
- High-error capture.
- High-latency capture.
- Security events.

## Terraform Boundary

- No X-Ray configuration is created.
- No trace is collected.
- No sampling rule is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No tracing resource, sampling rule, trace or observability resource was
created by this document.