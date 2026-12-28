# Al ver v1.6 — MT5 + TradingView workflow and broker eligibility

## Scope
Adds a safe TradingView alert-ingestion boundary and documents the MT5 read-only data route. It does not connect a live broker account, submit orders, or automate execution.

## MT5 route
- Install the official MetaTrader 5 desktop terminal from a broker that legally onboards the account.
- Run a separately deployed Windows-side MT5 bridge using MetaQuotes' official Python integration and the MetaTrader5 package.
- The bridge exposes only authenticated candle/account-read endpoints required by Al ver. Never expose terminal credentials to browser code.
- src/trading/market-data.ts calls the bridge over HTTPS and validates symbol, timeframe, timestamps and candle order.
- Use demo credentials first. A local MT5 terminal and bridge must actually be running before live data is available.
- Official reference: https://www.mql5.com/en/docs/python_metatrader5

## TradingView route
- TradingView is the charting, indicator and alert layer; it is not natively connected to a generic MT5 account.
- Create a TradingView alert and configure its webhook URL to the Al ver HTTPS alert endpoint once deployed.
- Use the JSON contract in src/trading/tradingview.ts. Store the random token only in server secrets; never put it in a public Pine script, source repository, or client application.
- Validate TLS, rate limits, payload size, token, timestamp and duplicate alertId at the HTTP gateway. Persist a deduplication key before forwarding the normalized alert to SILO.
- TradingView alerts are corroborating research inputs only. They do not place orders or override SILO risk vetoes.
- A TradingView chart/broker integration is separate from MT5. TradingView's broker panel supports listed integrations; MT5 accounts generally need a separately engineered bridge for order routing. No order routing is implemented here.

## Broker decision for a person connected with Iran

Eligibility depends on legal country of residence and the exact contracting entity, not nationality, language, IP address or marketing claims.

### Conditional candidate: Alpari (Parlance Trading Ltd / Mwali)
- Its Persian account page lists MT5 Standard with a stated minimum deposit of USD/EUR 100, ECN and Pro ECN options, and says Iranian residents/citizens are excluded from ETF trading.
- Its English registration page states that this entity does not provide services to residents of the EU, UK, USA, Japan, Canada, Australia, North Korea, Syria, Sudan and Cuba.
- Therefore Alpari is only a candidate to investigate for a person actually resident in Iran; it is not a recommendation for an EU resident. Confirm the exact legal entity, account type, permitted country, deposits and withdrawals in writing before opening or funding an account.
- The Mwali/Comoros entity is not equivalent to a top-tier EU/UK regulated broker. MT5 availability is not proof of strong investor protection.
- Official pages: https://alpariworld.com/fa/trading-accounts/ and https://alpariworld.com/en/register/open-account/

### Not recommended for Iran residents: Moneta Markets
Its own help centre explicitly lists Iran among restricted jurisdictions. Third-party rankings do not override the broker's own eligibility restriction.
- Official restriction page: https://help.monetamarkets.com/hc/en-us/articles/55899994899993-Does-Moneta-Markets-accept-clients-from-all-countries

## Before funding any broker
1. Ask support in writing: "I am legally resident in [country]. Which exact legal entity will contract with me, and can it onboard me using my real documents?"
2. Ask for the regulator name, licence number and exact contracting entity; verify them on the regulator's own register.
3. Confirm MT5 availability for the exact account type, symbol list, spreads/commission, swap, margin close-out and negative-balance policy.
4. Confirm deposit and withdrawal methods in your own name and test a small withdrawal before scaling.
5. Never use false residence details, another person's identity, or a VPN to bypass restrictions.

## Rollout gates
1. Deploy MT5 read-only bridge on a secured Windows host.
2. Deploy TradingView webhook endpoint behind HTTPS, authentication, rate limiting and deduplication.
3. Connect both feeds to SILO as separately labelled observations.
4. Run demo/paper tests and compare candle timestamps/prices against the broker terminal.
5. No live order execution until independent risk controls, contract metadata, tests, backtests and explicit user approval exist.
