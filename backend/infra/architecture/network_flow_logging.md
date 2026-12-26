# LinkCraftor Development Network Flow Logging

## Phase
6.1.9 — Network Flow Logging

## Status
DESIGN BASELINE — Not deployed

## Environment

- Provider: AWS
- Environment: DEVELOPMENT
- AWS account: 569539927870
- Region: eu-west-1
- VPC CIDR: 10.10.0.0/16

## Purpose

VPC Flow Logs provide network evidence for security investigation,
connectivity troubleshooting, operational analysis and certification.

## Required Scope

The target implementation must capture traffic for the dedicated
LinkCraftor DEVELOPMENT VPC, including:

- Public ingress subnets.
- Private application subnets.
- Private worker subnets.
- Private data subnets.
- VPC endpoints.
- NAT Gateway paths.
- AWS Network Firewall paths.
- Accepted and rejected traffic.

## Required Metadata

The selected format must identify, where supported:

- Account and region.
- VPC and subnet.
- Network interface.
- Source and destination.
- Source and destination ports.
- Protocol.
- Action.
- Traffic status.
- Time.
- Bytes and packets.

## Log Destination

The final implementation must use an approved centralized AWS
destination, such as CloudWatch Logs or Amazon S3.

The destination must define:

- Ownership.
- Retention.
- Encryption.
- Access control.
- Cost allocation.
- Recovery.
- Deletion protection where required.

## Security and Monitoring

Flow-log access requires least privilege, encryption, environment
isolation and auditability.

Monitoring should detect:

- Repeated rejected connections.
- Unexpected public exposure.
- Worker connections to unknown destinations.
- Data-tier outbound traffic.
- Port scanning.
- Firewall bypass attempts.
- Abnormal NAT volume.
- Cross-tier or cross-environment traffic.

## Privacy

Flow Logs contain network metadata, not application-content storage.
They must be handled as operational security data.

## Failure Behavior

If log delivery becomes unavailable:

- Network enforcement must continue.
- Observability loss must be visible.
- Recovery must restore delivery.
- Certification must record the affected period.

## Terraform Boundary

No VPC Flow Log, log group, S3 bucket, IAM logging role, retention
policy or alert is created by this document. Terraform apply is not
authorized.

## Deployment Status

No AWS flow-logging or observability resource was created by this
document.