import pandas as pd
import streamlit as st
from simulator import signals, simulate, summary

st.title("Historical paper trading")
st.caption("Long-only spot simulation using uploaded historical prices. No exchange orders are placed.")
file = st.file_uploader("CSV with date and close columns (one asset)", type="csv")
if not file:
    st.stop()
df = pd.read_csv(file)
df.columns = df.columns.str.lower().str.strip()
if not {"date", "close"} <= set(df.columns):
    st.error("The CSV needs 'date' and 'close' columns.")
    st.stop()
name_col = next((c for c in ("asset", "symbol", "ticker") if c in df.columns), None)
if name_col:
    df = df[df[name_col] == st.selectbox("Asset", sorted(df[name_col].dropna().unique()))]
df["date"] = pd.to_datetime(df["date"], errors="coerce", utc=True)
df = df.dropna(subset=["date", "close"]).sort_values("date")
df = df[df["close"] > 0]
if len(df) < 100:
    st.error("Use at least 100 rows.")
    st.stop()

left, right = st.columns(2)
with left:
    starting_cash = st.number_input("Virtual starting balance ($)", min_value=10.0,
                                    value=100.0, step=10.0)
with right:
    max_loss_pct = st.number_input("Stop simulation at loss (%)", min_value=0.1,
                                   max_value=50.0, value=2.0, step=0.5)
equity_floor = starting_cash * (1 - max_loss_pct / 100)
st.info(
    f"Example: with ${starting_cash:,.2f} starting equity, the simulation stops "
    f"and blocks new entries at about ${equity_floor:,.2f}."
)
st.caption(
    "This is a bar-based simulation, not a guaranteed loss cap. Price gaps, "
    "slippage, and fees can make the final equity lower than the selected floor."
)

fee = st.slider("Fee per trade %", 0.0, 1.0, 0.1) / 100
slip = st.slider("Slippage %", 0.0, 5.0, 0.2) / 100
stop = st.slider("Stop-loss %", 1.0, 30.0, 8.5) / 100
period = st.radio("Period", ["First 70% (tuning)", "Last 30% (unseen test)"])
cut = int(len(df) * 0.7)

rows, curves = {}, {}
for name, sig in signals(df["close"]).items():
    part = slice(0, cut) if period.startswith("First") else slice(cut, None)
    equity, trades = simulate(
        df["close"].iloc[part], sig.iloc[part], cash=starting_cash,
        fee=fee, slippage=slip, stop=stop, equity_floor=equity_floor,
    )
    rows[name] = {**summary(equity, start=starting_cash), "Orders": len(trades)}
    curves[name] = equity.values
dates = df["date"].iloc[:cut] if period.startswith("First") else df["date"].iloc[cut:]
st.line_chart(pd.DataFrame(curves, index=dates.values))
st.dataframe(pd.DataFrame(rows).T)
st.caption("Past data only. Not a forecast or advice.")
