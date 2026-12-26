# LinkCraftor Service-Level Indicators Architecture

## Phase

17.1.8 — Service-Level Indicators

## Status

DESIGN BASELINE — Not deployed

## Purpose

Service-level indicators measure whether LinkCraftor services are meeting
approved reliability and performance expectations.

## SLI Categories

SLIs may include:

- Availability.
- Request latency.
- Error rate.
- Successful authentication.
- Job completion.
- Queue age.
- Worker throughput.
- Runtime completion.
- Database availability.
- Recovery time.
- Deployment success.

## Requirements

Each SLI must define:

- Service.
- Measurement.
- Source metric.
- Calculation.
- Time window.
- Environment.
- Owner.
- Threshold.
- Review process.

## Relationship to SLOs

SLIs provide measurements. Service-level objectives and error budgets
require a separate approved operational policy.

## Tenant Fairness

Where applicable, SLIs must expose unacceptable impact on a tenant or
workspace without revealing private customer data.

## Terraform Boundary

- No SLI resource is created.
- No dashboard is created.
- No alert is created.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No SLI, dashboard, metric, alert or AWS resource was created by this
document.