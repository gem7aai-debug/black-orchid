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
             slippage=0.002, stop=0.085, equity_floor=None,
             trade_size=None, take_profit=None, daily_loss_limit=None,
             timestamps=None):
    """Simulate long-only spot trades, filling signals on the next bar.

    Once marked-to-market equity reaches equity_floor, any position is sold
    and no more entries are allowed for the rest of the simulation.
    Optional trade sizing, take-profit and daily-loss controls support
    paper-only strategy comparisons; timestamps are required for daily limits.
    """
    close, signal = close.reset_index(drop=True), signal.reset_index(drop=True)
    if len(close) != len(signal):
        raise ValueError("Close prices and signals must have the same length.")
    if trade_size is not None and trade_size <= 0:
        raise ValueError("Trade size must be positive.")
    if take_profit is not None and take_profit <= 0:
        raise ValueError("Take-profit percentage must be positive.")
    if daily_loss_limit is not None:
        if daily_loss_limit <= 0:
            raise ValueError("Daily loss limit must be positive.")
        if timestamps is None or len(timestamps) != len(close):
            raise ValueError("Daily loss limits require one timestamp per price.")
        timestamps = pd.to_datetime(timestamps, utc=True, errors="coerce")
        if timestamps.isna().any():
            raise ValueError("Timestamps must all be valid dates.")
        timestamps = pd.Series(timestamps).reset_index(drop=True)

    units, entry, blocked, halted, equity, trades = 0.0, 0.0, False, False, [], []
    current_day, day_start_equity, daily_blocked = None, float(cash), False
    for i, price in enumerate(close):
        want = int(signal.iloc[i - 1]) if i else 0
        marked_equity = cash + units * price
        if daily_loss_limit is not None:
            day = timestamps.iloc[i].date()
            if day != current_day:
                current_day = day
                day_start_equity = marked_equity
                daily_blocked = False
            elif day_start_equity - marked_equity >= daily_loss_limit:
                daily_blocked = True

        if equity_floor is not None and marked_equity <= equity_floor:
            if units:
                cash += units * price * (1 - slippage) * (1 - fee)
                trades.append({"bar": i, "side": "SELL", "price": price,
                               "reason": "equity floor", "cash": cash})
                units = 0.0
            halted = True
        if not want:
            blocked = False  # after a stop, wait for a fresh signal
        stopped = units > 0 and price <= entry * (1 - stop)
        took_profit = (
            units > 0 and take_profit is not None
            and price >= entry * (1 + take_profit)
        )
        if units and (stopped or took_profit or not want):
            cash += units * price * (1 - slippage) * (1 - fee)
            trades.append({"bar": i, "side": "SELL", "price": price,
                           "reason": ("stop" if stopped else
                                      "take profit" if took_profit else "signal"),
                           "cash": cash})
            units = 0.0
            blocked = (stopped or took_profit) and bool(want)
        elif not units and want and not blocked and not halted and not daily_blocked:
            if trade_size is None:
                notional = cash
                entry = price * (1 + slippage)
                units = notional * (1 - fee) / entry
                cash = 0.0
            else:
                notional = min(float(trade_size), cash / (1 + fee))
                if notional > 0:
                    entry = price * (1 + slippage)
                    units = notional / entry
                    cash -= notional * (1 + fee)
            if units:
                trades.append({"bar": i, "side": "BUY", "price": price,
                               "reason": "signal", "cash": cash})
        equity.append(cash + units * price)
    return pd.Series(equity), pd.DataFrame(trades)

def summary(equity: pd.Series, start=100.0) -> dict:
    if equity.empty:
        raise ValueError("Cannot summarize an empty equity series.")
    return {"Final $": round(equity.iloc[-1], 2),
            "Return %": round((equity.iloc[-1] / start - 1) * 100, 2),
            "Worst drop %": round((equity / equity.cummax().clip(lower=start) - 1).min() * 100, 2)}
