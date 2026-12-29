"""Paper trading only: no keys, no wallet, no real orders."""
import pandas as pd

def signals(close: pd.Series) -> dict:
    """1 = hold the asset, 0 = hold cash."""
    return {
        "Buy and hold": pd.Series(1, index=close.index),
        "Trend (10/30 average)": (close.rolling(10).mean() > close.rolling(30).mean()).astype(int),
        "Breakout (20 bars)": (close > close.shift(1).rolling(20).max()).astype(float)
            .where((close > close.shift(1).rolling(20).max()) | (close < close.shift(1).rolling(10).min()))
            .ffill().fillna(0).astype(int),
        "Dip buyer": (close < close.rolling(20).mean() * 0.97).astype(int),
    }

def simulate(close: pd.Series, signal: pd.Series, cash=100.0, fee=0.001,
             slippage=0.002, stop=0.085, equity_floor=None):
    """Simulate long-only spot trades, filling signals on the next bar.

    Once marked-to-market equity reaches equity_floor, any position is sold
    and no more entries are allowed for the rest of the simulation.
    """
    close, signal = close.reset_index(drop=True), signal.reset_index(drop=True)
    units, entry, blocked, halted, equity, trades = 0.0, 0.0, False, False, [], []
    for i, price in enumerate(close):
        want = int(signal.iloc[i - 1]) if i else 0
        marked_equity = cash + units * price
        if equity_floor is not None and marked_equity <= equity_floor:
            if units:
                cash = units * price * (1 - slippage) * (1 - fee)
                trades.append({"bar": i, "side": "SELL", "price": price,
                               "reason": "equity floor", "cash": cash})
                units = 0.0
            halted = True
        if not want:
            blocked = False  # after a stop, wait for a fresh signal
        stopped = units > 0 and price <= entry * (1 - stop)
        if units and (stopped or not want):
            cash = units * price * (1 - slippage) * (1 - fee)
            trades.append({"bar": i, "side": "SELL", "price": price,
                           "reason": "stop" if stopped else "signal", "cash": cash})
            units, blocked = 0.0, stopped and bool(want)
        elif not units and want and not blocked and not halted:
            entry = price * (1 + slippage)
            units = cash * (1 - fee) / entry
            trades.append({"bar": i, "side": "BUY", "price": price, "reason": "signal", "cash": cash})
            cash = 0.0
        equity.append(cash + units * price)
    return pd.Series(equity), pd.DataFrame(trades)

def summary(equity: pd.Series, start=100.0) -> dict:
    if equity.empty:
        raise ValueError("Cannot summarize an empty equity series.")
    return {"Final $": round(equity.iloc[-1], 2),
            "Return %": round((equity.iloc[-1] / start - 1) * 100, 2),
            "Worst drop %": round((equity / equity.cummax().clip(lower=start) - 1).min() * 100, 2)}
