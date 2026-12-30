# Al ver Dashboard

A read-only local dashboard for the paper portfolio.

## Open
Open `index.html` in a modern browser. No build step, external CDN, login service, or network request is required.

## Load portfolio
In the Kaggle/Colab research run, the SILO runner writes:
`alver_output/paper_portfolio.json`

Download that JSON artifact from the notebook session, then choose **بارگذاری فایل پرتفوی** in the dashboard. The page shows virtual equity, realized/unrealized P&L, fees, open risk, drawdown, open positions, and closed trades. **خروجی JSON** exports the loaded state.

## Boundaries
- This page is local and read-only; it does not connect to an exchange or send orders.
- The displayed account is virtual paper-trading state, not a real balance.
- Kaggle/Colab files are temporary unless downloaded and retained.
- A hosted multi-user dashboard, authenticated API, persistent database, and public deployment are not part of this static page.
