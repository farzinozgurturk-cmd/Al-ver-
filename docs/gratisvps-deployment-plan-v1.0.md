# GratisVPS deployment plan for Al ver (free one-year host)

Status: preparation only. No GratisVPS account or server has been created by this repository change.

## Provider terms checked
The provider currently advertises a $0 free plan for one year: 2 vCPU, 2 GB RAM, 40 GB NVMe, 5 TB/month traffic, KVM, shared IPv4 and IPv6, root SSH, and email-only signup (no card or phone verification). The server and its data are automatically deleted at the end of the one-year term. Shared IPv4 means inbound service exposure may require provider-assigned ports/NAT; confirm the actual port mapping in the client panel before publishing an API.

Official pages:
- https://gratisvps.net/
- https://gratisvps.net/get-started.html
- https://gratisvps.net/plans.html
- https://gratisvps.net/terms.html

## Intended role
Use GratisVPS as the primary *test host* for Al ver's Kronos API, not as a production trading host yet. The 2 GB RAM / 2 vCPU instance is suitable for testing lightweight services, but Kronos inference may exceed its memory or CPU budget. Do not promise successful inference until measured on the actual instance.

## Important limits
- No cryptocurrency mining is permitted by the provider's acceptable-use rules. Al ver's market-analysis API is not mining; do not deploy QALAR or any mining workload on this VPS.
- The free plan has shared IPv4/IPv6 and a shared network port. Confirm inbound port mapping and whether HTTPS can be exposed safely.
- Keep secrets out of GitHub. Set KRONOS_API_KEY on the host only.
- Pin KRONOS_MODEL_REVISION to a verified immutable Hugging Face revision before enabling inference.
- Do not expose the inference API publicly until HTTPS, authentication, firewall rules and rate limits are configured.
- The one-year server is automatically deleted at term end. Export logs and back up configuration/data regularly; do not rely on the VPS as the only copy.

## Setup after the owner creates the account
1. Sign up at https://gratisvps.net/ using the owner's real email and verify it.
2. Select Ubuntu LTS in Germany or France (compare latency from the intended users), KVM free plan, and confirm the order remains $0 with no payment details.
3. Save the SSH host, assigned port, username and access method in the owner's password manager. Never send passwords or private SSH keys in chat.
4. Connect using SSH, update packages, create a non-root deploy user, install Docker Engine and Compose, enable the firewall, and allow only SSH plus the confirmed HTTPS ingress route.
5. Clone the Al ver repository and build the existing image:
   `docker build -f services/kronos_api/Dockerfile -t alver-kronos .`
6. Set KRONOS_API_KEY and a verified KRONOS_MODEL_REVISION as host environment secrets, then run one worker only.
7. Check GET /health, inspect memory/CPU during model load, and run a single authenticated forecast request with 400–512 closed candles. If the process is OOM-killed or too slow, keep the host for lightweight API/monitoring only and do not upgrade automatically.
8. Only after a successful test, connect the private endpoint to Al ver backend. Keep all order execution disabled until separate validation and user approval.

## Current repository service contract
The existing service is in services/kronos_api/ and exposes GET /health plus authenticated POST /v1/forecast. It returns exactly three forecast candles and is research-only. The existing Dockerfile clones a pinned upstream Kronos source commit, but the Hugging Face model revision is not yet pinned. No live market feed, model endpoint or Al ver UI connection is created by this document.

## Cost rule
Stay on the $0 plan. Never select a paid upgrade, add paid IPv4, or activate another paid resource without the owner's explicit approval.