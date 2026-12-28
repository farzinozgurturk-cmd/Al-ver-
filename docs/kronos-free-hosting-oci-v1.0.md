# Al ver — Free hosting fallback for Kronos (Oracle Cloud Always Free)

## Policy

Prefer a genuinely Always Free resource for development and hosting. Do not switch to a paid Railway, Oracle, or other cloud resource, enable Pay As You Go, or exceed free quotas without the user's explicit choice after explaining the expected cost. Keep Railway as an optional paid fallback only; do not deploy to it by default.

## Candidate: Oracle Cloud Infrastructure (OCI) Always Free

Official references:
- Always Free resources: https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm
- Free Tier FAQ: https://www.oracle.com/cloud/free/faq/

Oracle currently documents, subject to eligibility and home-region capacity:
- Ampere A1 compute: up to 1,500 OCPU-hours and 9,000 GB-hours monthly, equivalent to a total of 2 OCPUs and 12 GB RAM for an Always Free tenancy.
- Up to 200 GB combined block-volume storage in the home region.
- The Always Free resources remain available after the 30-day trial, if provisioned within the Always Free limits.
- A trial may request a payment card for identity verification. Do not upgrade the tenancy to Pay As You Go for this project without explicit user approval.

Important limitations:
- A1 is ARM64, not x86_64. The Docker image and all Python dependencies (especially PyTorch) must be verified on ARM64 before deployment.
- No GPU is included in the stated free A1 compute allocation. Kronos inference will run on CPU and may be slow.
- Oracle can reclaim idle Always Free compute instances. Its published idle test checks CPU, network, and (for A1) memory utilization over a 7-day period.
- Home-region capacity may be unavailable ("out of host capacity"). Availability is not guaranteed.
- Monitor quotas and billing. Create only resources explicitly marked Always Free; do not provision paid shapes, disks, IP/network extras, or other chargeable resources.

## Kronos deployment plan on OCI

1. User creates/has an OCI Free Tier account and confirms the tenancy's home region. Do not request passwords, payment-card details, API keys, or private credentials in chat.
2. Before provisioning, verify the chosen VM shape, boot volume, public IP/network configuration, and all resources are explicitly Always Free eligible.
3. Use an Ubuntu ARM64 A1 VM within the 2 OCPU / 12 GB monthly Always Free allowance.
4. Verify the existing Dockerfile builds on ARM64. If it does not, preserve the current Dockerfile and add a separate ARM64-specific Dockerfile or build configuration; do not overwrite existing files.
5. Configure KRONOS_API_KEY and an immutable, verified KRONOS_MODEL_REVISION in the VM's secret/environment manager. Never commit secrets.
6. Run the service privately where possible, expose HTTPS only through a secured reverse proxy, and restrict inbound traffic. Do not expose an unauthenticated inference endpoint.
7. Verify /health and an authenticated /v1/forecast request using valid closed historical candles before calling the service deployed.
8. Benchmark CPU inference latency and memory use. If it is too slow or exceeds free limits, stop and ask the user before proposing a paid host.
9. Connect the resulting HTTPS endpoint to the Al ver backend only after successful health and inference tests.

## Current state

This document is a deployment plan, not a deployment. No OCI account, VM, network, secrets, or live Kronos endpoint has been created or configured. Railway remains an optional fallback and has not been deployed. GitHub Actions/CI is not a permanent inference host.
