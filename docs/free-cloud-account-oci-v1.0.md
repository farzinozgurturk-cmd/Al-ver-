# Al ver — Free cloud account and hosting plan

## Default policy
- Prefer free tiers and Always Free resources.
- Never enable Pay As You Go, provision paid resources, or exceed free quotas without the user's explicit approval.
- Keep Railway as an optional paid fallback only.
- Do not ask the user to share passwords, card details, API keys, recovery codes, or private credentials in chat.

## Primary candidate: Oracle Cloud Free Tier (OCI)
Official signup: https://signup.oraclecloud.com/
Free Tier details: https://www.oracle.com/cloud/free/
Official FAQ: https://www.oracle.com/cloud/free/faq/

One OCI account is a cloud account that can provide:
- Always Free compute VM resources, subject to home-region capacity and eligibility.
- Object Storage for backups and files, within the Always Free quota.
- Block storage, networking, monitoring, logging and selected database services, subject to Always Free limits.
- A temporary trial credit offer may also appear, but this project must use only resources explicitly labelled Always Free unless the user approves a paid/trial resource.

Current published compute allowance includes up to 2 total OCPUs and 12 GB RAM for Ampere A1 ARM compute, subject to the official quota, region capacity and eligibility. This is ARM64 CPU hosting, not a GPU server. Kronos may therefore run slower than on a paid GPU host.

## Account creation constraints
The account must be created by the user because Oracle verifies identity and may require a mobile number and credit/debit card. The card is used for identity verification and may receive a temporary authorization hold. Oracle states that it does not charge the card unless the account is upgraded; do not upgrade.
- Use the user's real country, address, phone and identity information.
- Choose the home region carefully; Always Free compute resources are provisioned in that region and it cannot be changed later.
- Oracle permits one Free Tier account per person; do not create duplicate accounts.
- Never send credentials or card details to ChatGPT.

## Suggested Al ver use
1. OCI Compute: host the private Kronos inference API.
2. OCI Object Storage: optional backups for non-secret datasets, logs and model artifacts where licensing permits.
3. OCI Autonomous Database or another Always Free database: consider only if needed and after checking current quota and compatibility.
4. Keep secrets such as KRONOS_API_KEY in a server-side secret manager/environment, never in GitHub or client code.
5. Restrict network access and expose only authenticated HTTPS endpoints.
6. Verify ARM64 Docker build, memory, CPU inference latency, /health and an authenticated /v1/forecast request before calling it deployed.

## Current status
- User does not yet have an OCI account.
- No OCI account, tenancy, VM, object-storage bucket, database, network, secret, or Kronos endpoint has been created.
- The user must complete Oracle's identity and billing verification themselves.
- Railway project/service may exist as an optional fallback, but no Kronos deployment has been run there and no paid plan has been enabled.
