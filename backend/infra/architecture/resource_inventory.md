# LinkCraftor Cloud Resource Inventory Architecture

## Phase

18.1.1 — Resource Inventory

## Status

DESIGN BASELINE — Not deployed

## Selected AWS Services

- AWS Config where approved.
- AWS Systems Manager.
- Amazon CloudWatch.
- AWS Organizations and account metadata where available.

## Purpose

Resource inventory provides a trusted record of LinkCraftor cloud resources,
ownership, environment, region, lifecycle and operational status.

## Inventory Fields

Every resource should record:

- Resource identifier.
- Resource type.
- Environment.
- Account.
- Region.
- Owner.
- Service.
- Lifecycle status.
- Cost allocation.
- Security classification.
- Recovery classification.
- Last review.
- Terraform ownership where applicable.

## Requirements

Inventory must identify:

- Unknown resources.
- Orphaned resources.
- Unmanaged resources.
- Expired resources.
- Resources in the wrong environment.
- Resources without owners.
- Resources without required tags.

## Terraform Boundary

- No inventory service is created.
- No AWS Config recorder is created.
- No resource is tagged.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No inventory, recorder, tag or AWS resource was created by this document.