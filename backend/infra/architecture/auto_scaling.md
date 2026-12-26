# LinkCraftor Auto Scaling Architecture

## Phase

15.1.1 — Auto Scaling

## Status

DESIGN BASELINE — Not deployed

## Selected AWS Services

- Amazon ECS Service Auto Scaling.
- AWS Application Auto Scaling.
- Amazon CloudWatch.
- Amazon ECS on AWS Fargate.

## Purpose

Auto scaling adjusts compute capacity according to approved workload
signals while protecting service availability and cost boundaries.

## Scaling Signals

Potential signals include:

- CPU utilization.
- Memory utilization.
- Request count.
- Request latency.
- Queue depth.
- Queue age.
- Job throughput.
- Runtime execution time.
- Error rates.
- Capacity availability.

## Scaling Controls

Every scalable service must define:

- Minimum capacity.
- Desired capacity.
- Maximum capacity.
- Scale-out threshold.
- Scale-in threshold.
- Cooldown behavior.
- Stabilization period.
- Emergency limit.
- Owner.

## Safety

Auto scaling must not create uncontrolled cost or allow one tenant to
consume all shared capacity.

## Terraform Boundary

- No scaling policy is created.
- No ECS service is created.
- No CloudWatch alarm is created.
- No Fargate task is launched.
- No AWS resource is modified.
- Terraform apply is not authorized.

## Deployment Status

No scaling policy, alarm, service, task or AWS resource was created by this
document.