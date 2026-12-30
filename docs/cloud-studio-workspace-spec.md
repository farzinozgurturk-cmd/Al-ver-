# Al ver Cloud Studio — Workspace specification

## Product direction

Build an independent, self-owned workspace for Al ver, using the general interaction model the user valued in Floot: persistent project navigation, a clear workspace identity, overview, preview, source files, runtime controls, data, deployments, logs and settings. This is an original implementation; it does not reuse Floot source code, branding or proprietary assets.

## Workspace areas

- **Overview:** repository and infrastructure status, quick links, activity and latest cloud reports.
- **Preview:** isolated preview surface; clearly marked as a preview until a real app runtime is connected.
- **Files & code:** curated navigation into the real GitHub repository. Editing is performed through GitHub until a secure editor integration is built.
- **SILO agents:** Trend, Momentum, Volume, Volatility, FVG, Gold, News, Risk, On-Chain Intelligence and CVD. Presence in source is not proof of a running agent.
- **Research & strategy:** three-candle forecast, Kronos optional inference, OHLCV, CVD and Bitcoin on-chain context.
- **Paper portfolio:** import/export of the Runner's virtual portfolio file; no real orders.
- **Runtimes:** GitHub source control, Kaggle primary compute and Google Colab fallback.
- **Database & reports:** read-only report listing and local JSON preview; server-side token only.
- **Deployments:** truthful deployment status and Cloudflare Worker/D1 configuration.
- **Logs & CI:** GitHub Actions links and test status.
- **Settings:** architecture, access boundaries and security policies.

## Architecture constraints

- GitHub remains the source of truth.
- Kaggle is primary temporary compute; Google Colab is secondary temporary compute.
- Railway stays disabled. No paid infrastructure, plan or credits without explicit approval.
- Floot is replaced by the independent Cloud Studio, but existing Al ver modules must be integrated rather than discarded.
- Toobit remains the only planned exchange integration and read-only first. KuCoin is disabled. Forex remains disabled until a broker feed and session calendar exist.
- No exchange keys in browser storage, no withdrawals/transfers, and no live order endpoints.
- Research and paper simulation are isolated. Missing data, stale data and unexecuted runtimes must be labelled honestly.
- Cloudflare deployment remains pending until the user's authorized account, D1 database ID, exact allowed origin and server-side ingestion secret are configured.

## Interaction and responsive behavior

- Desktop: persistent left navigation and sticky top status bar.
- Mobile: compact bottom navigation plus a complete More page for secondary destinations.
- Every page has an explicit status boundary: in repository, ready for manual run, requires account configuration, or deployed.
- Report upload previews locally. Cloud ingestion is performed by the Runner with a server-side secret, never by exposing the token in browser JavaScript.

## Verification

CI runs Worker API tests, ingestion security tests, workspace navigation/content smoke tests, inline JavaScript syntax checks, Runner publisher tests and deployment-file checks.
