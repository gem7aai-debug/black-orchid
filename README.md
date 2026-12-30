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

## 10/30 trend strategy comparison

The historical paper-trading page includes an optional bot-style comparison
based on a 10/30 moving-average signal. It uses virtual quote-sized entries,
close-based stop-loss and take-profit checks, a daily pause for new entries,
and the page's overall simulation floor. It is a historical simulation only:
it has no exchange account connection and cannot place orders. Bar closing
prices do not model intrabar execution, and results are not forecasts.

## Bybit Testnet (optional)

The Bybit page is restricted to `https://api-testnet.bybit.com` and only reads
Testnet wallet balances. It does not submit orders or connect to Bybit
production. Requests are made by the app server, so a VPN on the user's device
does not change the hosted server's network location.

Create separate Bybit Testnet API credentials. Do not use production account
credentials. For local development, store the credentials outside the
repository in `.streamlit/secrets.toml`:

```toml
BYBIT_TESTNET_API_KEY = "your-testnet-api-key"
BYBIT_TESTNET_API_SECRET = "your-testnet-api-secret"
```

For Streamlit Community Cloud, add the same two values in the deployed app's
Settings → Secrets. Never commit secrets, paste them in chat, or include them
in a GitHub upload.
