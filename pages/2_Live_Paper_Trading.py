import json, time
from pathlib import Path
import pandas as pd
import streamlit as st
from live_data import hourly_closes, HOUR
from simulator import signals, simulate, summary

STORE = Path("track_record.json")   # when each track record started
st.title("Live paper trading")
st.caption("Public Binance prices with simulated, long-only spot trades. No account connection or real orders.")
symbol = st.selectbox("Market", ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT"])
starts = json.loads(STORE.read_text()) if STORE.exists() else {}

record = starts.get(symbol)
if record is None:
    starting_cash = st.number_input("Virtual starting balance ($)", min_value=10.0,
                                    value=100.0, step=10.0)
    max_loss_pct = st.number_input("Stop simulation at loss (%)", min_value=0.1,
                                   max_value=50.0, value=2.0, step=0.5)
    equity_floor = starting_cash * (1 - max_loss_pct / 100)
    st.info(f"Simulation floor: about ${equity_floor:,.2f}. New entries stop at this equity.")
    st.caption(
        "This is a simulated stop, not a guaranteed loss cap. Price gaps, slippage, "
        "and fees can make final equity lower than the selected floor."
    )
    if st.button("Start track record"):
        starts[symbol] = {
            "started_ms": int(time.time() * 1000),
            "starting_cash": starting_cash,
            "equity_floor": equity_floor,
        }
        STORE.write_text(json.dumps(starts))
        st.rerun()
    st.stop()

if isinstance(record, dict):
    start = int(record["started_ms"])
    starting_cash = float(record["starting_cash"])
    equity_floor = float(record["equity_floor"])
else:
    # Older track records stored only their start timestamp.
    start = int(record)
    starting_cash = 100.0
    equity_floor = 98.0

@st.fragment(run_every=60)
def board():
    try:
        df = hourly_closes(symbol, start - 60 * HOUR)  # 60 bars of warm-up
    except OSError as e:
        st.error(f"Could not reach the price source: {e}")
        return
    live = (df["open_ms"] + HOUR > start).to_numpy()
    st.caption(f"Started {pd.to_datetime(start, unit='ms'):%d %b %Y %H:%M} UTC. "
               f"Virtual start: ${starting_cash:,.2f}; simulation floor: ${equity_floor:,.2f}. "
               "Source: Binance public data. No real orders.")
    if live.sum() < 2:
        st.info("Waiting for the first two hourly candles to close.")
        return
    rows, curves, log = {}, {}, []
    for name, sig in signals(df["close"]).items():
        equity, trades = simulate(
            df["close"][live], sig[live], cash=starting_cash,
            equity_floor=equity_floor,
        )
        rows[name] = {**summary(equity, start=starting_cash), "Orders": len(trades)}
        curves[name] = equity.values
        if len(trades):
            times = pd.to_datetime(df["open_ms"][live].iloc[trades["bar"]] + HOUR, unit="ms")
            log.append(trades.assign(strategy=name, time_utc=times.values))
    index = pd.to_datetime(df["open_ms"][live] + HOUR, unit="ms")
    st.line_chart(pd.DataFrame(curves, index=index.values))
    st.dataframe(pd.DataFrame(rows).T)
    if log:
        st.subheader("Trade log")
        st.dataframe(pd.concat(log).sort_values("time_utc", ascending=False)
                     [["time_utc", "strategy", "side", "price", "reason", "cash"]], hide_index=True)

board()
