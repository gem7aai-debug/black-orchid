# Educational Market Dashboard

A Streamlit app for exploring historical and live-price paper-trading simulations.
All existing strategies are long-only spot simulations; they do not place real orders.

## Run locally

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Run the tests with:

```powershell
python -m pytest -q
```

## Simulation risk stop

The paper-trading pages let you choose a virtual starting balance and a loss
threshold. For example, a $100 start with a 2% threshold stops new entries when
marked-to-market equity reaches about $98. The simulation closes any open
position at the current bar and then remains halted. A bar-based threshold is
not a guaranteed maximum loss: gaps, fees, and slippage may leave final equity
below the selected floor.

## Binance Spot Testnet (optional)

The Binance page is restricted to Binance Spot Testnet. It can read Testnet
balances and validate a sample order using Binance's non-executing
`/api/v3/order/test` endpoint. It never submits an order for execution and does
not connect to Binance production.

Create separate Spot Testnet API credentials from Binance's Spot Test Network.
Do not use production account credentials. For local development, store the
credentials outside the repository in `.streamlit/secrets.toml`:

```toml
BINANCE_TESTNET_API_KEY = "your-testnet-api-key"
BINANCE_TESTNET_API_SECRET = "your-testnet-api-secret"
```

For Streamlit Community Cloud, add the same two values in the deployed app's
Settings → Secrets. Never commit secrets, paste them in chat, or include them
in a GitHub upload.
