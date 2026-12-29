from urllib.error import URLError

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

from binance_testnet import (
    BinanceTestnetError,
    account_info,
    validate_market_order,
)

st.title("Binance Spot Testnet")
st.warning(
    "Testnet only. This page can read your fake-fund Testnet balances and validate "
    "a sample order. The sample order is not executed. No real-money trading is enabled."
)

try:
    api_key = st.secrets.get("BINANCE_TESTNET_API_KEY", "")
    api_secret = st.secrets.get("BINANCE_TESTNET_API_SECRET", "")
except StreamlitSecretNotFoundError:
    api_key = ""
    api_secret = ""

if not api_key or not api_secret:
    st.info("Add your Binance Spot Testnet credentials to Streamlit secrets to connect.")
    st.code(
        'BINANCE_TESTNET_API_KEY = "your-testnet-api-key"\n'
        'BINANCE_TESTNET_API_SECRET = "your-testnet-api-secret"',
        language="toml",
    )
    st.caption(
        "In Streamlit Community Cloud, add these under your app's Settings → Secrets. "
        "Never put keys in GitHub or share them in chat. Create Testnet keys only; "
        "do not use your Binance main account credentials."
    )
    st.stop()

if st.button("Connect to Testnet and read balances"):
    try:
        account = account_info(api_key, api_secret)
    except (BinanceTestnetError, URLError, TimeoutError) as error:
        st.error(f"Testnet connection failed: {error}")
    else:
        st.success("Connected to Binance Spot Testnet.")
        balances = [
            {"Asset": item["asset"], "Free": item["free"], "Locked": item["locked"]}
            for item in account.get("balances", [])
            if float(item["free"]) or float(item["locked"])
        ]
        if balances:
            st.dataframe(balances, hide_index=True)
        else:
            st.info("The Testnet account currently has no non-zero balances.")

st.subheader("Validate a sample market order")
st.caption("This calls Binance's Testnet order-validation endpoint; it does not place or fill an order.")
with st.form("testnet_order_validation"):
    symbol = st.selectbox("Symbol", ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT"])
    side = st.selectbox("Side", ["BUY", "SELL"])
    quantity = st.number_input("Base-asset quantity", min_value=0.000001,
                               value=0.001, format="%.6f")
    submitted = st.form_submit_button("Validate sample order")

if submitted:
    try:
        validate_market_order(symbol, side, quantity, api_key, api_secret)
    except (BinanceTestnetError, URLError, TimeoutError, ValueError) as error:
        st.error(f"Testnet validation failed: {error}")
    else:
        st.success(
            "Binance Testnet accepted the sample order for validation. "
            "Nothing was submitted for execution."
        )
