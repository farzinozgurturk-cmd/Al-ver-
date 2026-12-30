# CCXT futures adapter (optional)

Al ver now includes an optional CCXT adapter for Binance USD-M Futures and KuCoin
Futures. CCXT is an open-source dependency; it is not installed by the default
research runner. Install it only when this connector is needed:

```bash
python -m pip install -r services/local_runner/requirements-exchange.txt
```

## Safe defaults

- Sandbox mode is enabled by default.
- Public market data and account/position reads are supported.
- No withdrawal or transfer methods are implemented.
- Order placement requires an explicit per-call `confirm_live=True`.
- Live mode additionally requires `ALVER_CCXT_LIVE_TRADING=true` and
  `sandbox=False`. Keep this variable unset/false during testing.
- Use API keys with only the minimum required permissions; never enable
  withdrawals. Prefer read-only keys until sandbox validation is complete.

## Example (sandbox only)

```python
from services.local_runner.ccxt_futures import CCXTFuturesAdapter

client = CCXTFuturesAdapter("binanceusdm")  # sandbox=True by default
markets = client.markets()
ticker = client.ticker("BTC/USDT:USDT")
print(ticker["last"])
```

Exchange support, symbol formats, sandbox availability, and order parameters
vary by venue. This adapter does not enable automatic trading or connect SILO
signals to order execution. That integration requires separate risk controls
and end-to-end sandbox validation.
