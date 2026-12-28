# Al ver — KuCoin Futures connector

## Role in the architecture
- Binance remains the independent reference source for OHLCV and CVD research.
- KuCoin is a separate, optional Classic Futures execution venue.
- Kaggle is still an on-demand runtime, not an always-on trading server. The connector can check account/positions or run a test-order request while a notebook session is active; it does not provide 24/7 execution.
- No Railway, paid hosting, database, or persistent service is required for this connector.

## Implemented capabilities
- Signed KuCoin Classic Futures REST authentication (API key version 2 by default; version 1 can be selected explicitly).
- Read-only futures account overview and open-position retrieval.
- Order parameter validation.
- KuCoin `POST /api/v1/orders/test` support. This validates the order request but does not enter the matching engine.
- Live order method exists but is blocked unless both the call site passes `confirm_live=True` and `ALVER_KUCOIN_LIVE_TRADING=true` is explicitly configured.
- The active Binance/Kronos/SILO research pipeline never calls the live order method.
- No withdrawal, transfer, wallet, or key-management endpoints are implemented.

## Credentials
Add these only to Kaggle Secrets (or Colab Secrets), never to notebooks, source files, GitHub Actions logs, or chat:
- `KUCOIN_API_KEY`
- `KUCOIN_API_SECRET`
- `KUCOIN_API_PASSPHRASE`
- Optional: `KUCOIN_API_KEY_VERSION=2`

For the first connection check, create a KuCoin API key with General/read-only permissions only. The initial status command calls only the open-positions endpoint, which is documented with General permission. It deliberately does not call the futures account-overview endpoint because that endpoint requires Futures permission, which may also allow order placement. Do not enable Futures permission, withdrawals, or transfers for the first check. If the exchange requires IP allowlisting for any permission, do not disable that security control; use a stable, supported egress IP before enabling trading.

Run:
```bash
python services/local_runner/kucoin_futures.py status
```

A successful response reports account summary and open positions without printing credentials.

## Later trading activation
The live-order method is deliberately double-gated. Do not enable it until:
1. KuCoin confirms in writing that the user's residence and account are eligible for the relevant Futures product.
2. API read-only connection and position reconciliation pass.
3. Test-order validation passes using KuCoin's non-matching test endpoint.
4. Contract metadata, lot size, multiplier, price increment, leverage/risk limits, fees and funding are checked for each symbol.
5. The user explicitly approves live trading and each order has a separate confirmation.

The code's generic order validator cannot replace contract-specific sizing rules. The production order path must fetch contract specifications and calculate contract count from Al ver risk sizing before it is enabled.

## Official API endpoints
- Authentication: https://www.kucoin.com/docs-new/authentication
- Futures account overview: https://www.kucoin.com/docs-new/rest/account-info/account-funding/get-account-futures
- Futures positions: https://www.kucoin.com/docs-new/rest/futures-trading/positions/get-position-list
- Test order (does not enter matching): https://www.kucoin.com/docs-new/rest/futures-trading/orders/add-order-test
- Live order endpoint (double-gated in code): https://www.kucoin.com/docs-new/rest/futures-trading/orders/add-order

## Geographic / legal eligibility
The current KuCoin Terms of Use list restricted locations and can change. Iran is not named in the restricted-location list visible in the terms retrieved for this implementation, but that is not a guarantee of Iranian-resident eligibility or legal availability: sanctions screening, account-specific KYC, local law, IP-based controls, and product-level restrictions may still apply. The same terms list the Netherlands as a restricted location. Do not use VPNs, false residence details, or other methods to bypass geographic controls. Confirm eligibility directly with KuCoin before depositing or enabling trading.
