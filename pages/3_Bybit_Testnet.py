from urllib.error import URLError

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

from bybit_testnet import BybitTestnetError, wallet_balance

st.title("Bybit Testnet")
st.warning(
    "Testnet only. This page reads your fake-fund Bybit Testnet balances. "
    "It does not submit orders and cannot target Bybit production."
)

try:
    api_key = st.secrets.get("BYBIT_TESTNET_API_KEY", "")
    api_secret = st.secrets.get("BYBIT_TESTNET_API_SECRET", "")
except StreamlitSecretNotFoundError:
    api_key = ""
    api_secret = ""

if not api_key or not api_secret:
    st.info("Add your Bybit Testnet credentials to Streamlit secrets to connect.")
    st.code(
        'BYBIT_TESTNET_API_KEY = "your-testnet-api-key"\n'
        'BYBIT_TESTNET_API_SECRET = "your-testnet-api-secret"',
        language="toml",
    )
    st.caption(
        "In Streamlit Community Cloud, add these under your app's Settings → Secrets. "
        "Use Bybit Testnet credentials only. Never put keys in GitHub or share them "
        "in chat. Requests come from the hosted app, so a VPN on your computer does "
        "not change the app server's network location."
    )
    st.stop()

if st.button("Connect to Bybit Testnet and read balances"):
    try:
        account = wallet_balance(api_key, api_secret)
    except (BybitTestnetError, URLError, TimeoutError) as error:
        st.error(f"Testnet connection failed: {error}")
    else:
        st.success("Connected to Bybit Testnet.")
        balances = [
            {"Asset": coin["coin"], "Wallet balance": coin["walletBalance"]}
            for wallet in account["result"]["list"]
            for coin in wallet.get("coin", [])
        ]
        if balances:
            st.dataframe(balances, hide_index=True)
        else:
            st.info("The Testnet account currently has no non-zero balances.")

st.subheader("Order testing")
st.caption(
    "This integration is read-only: it does not submit or fill orders. "
    "Use the Paper Trading pages to simulate trades."
)
