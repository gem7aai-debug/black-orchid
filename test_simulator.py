import pandas as pd
from simulator import simulate

def test_fill_is_next_bar_and_costs_apply():
    eq, t = simulate(pd.Series([10.0, 10.0, 10.0]), pd.Series([1, 1, 0]))
    assert t.iloc[0]["bar"] == 1 and eq.iloc[-1] < 100

def test_stop_loss_sells():
    _, t = simulate(pd.Series([10.0, 10.0, 8.0, 8.0]), pd.Series([1, 1, 1, 1]))
    assert list(t["reason"]) == ["signal", "stop"]

def test_equity_floor_closes_position_and_blocks_new_entries():
    equity, trades = simulate(
        pd.Series([10.0, 10.0, 9.7, 9.7, 10.0, 10.0]),
        pd.Series([1, 1, 1, 1, 1, 1]),
        cash=100.0,
        equity_floor=98.0,
    )

    assert list(trades["reason"]) == ["signal", "equity floor"]
    assert trades.iloc[-1]["side"] == "SELL"
    assert equity.iloc[-1] == equity.iloc[2]
    assert equity.iloc[-1] < 98.0

def test_fixed_trade_size_keeps_remaining_cash_and_takes_profit():
    equity, trades = simulate(
        pd.Series([10.0, 10.0, 10.8, 10.8]),
        pd.Series([1, 1, 1, 1]),
        cash=100.0,
        fee=0,
        slippage=0,
        stop=0.05,
        trade_size=6.0,
        take_profit=0.08,
    )

    assert list(trades["side"]) == ["BUY", "SELL"]
    assert trades.iloc[-1]["reason"] == "take profit"
    assert trades.iloc[0]["bar"] == 1
    assert equity.iloc[1] == 100.0
    assert equity.iloc[-1] == 100.48

def test_daily_loss_limit_blocks_entries_until_next_day():
    dates = pd.to_datetime([
        "2026-01-01 00:00Z", "2026-01-01 01:00Z",
        "2026-01-02 00:00Z", "2026-01-02 01:00Z",
        "2026-01-02 02:00Z", "2026-01-02 03:00Z",
        "2026-01-03 00:00Z",
    ])
    _, trades = simulate(
        pd.Series([10.0, 10.0, 10.0, 8.0, 9.0, 10.0, 10.0]),
        pd.Series([1, 1, 1, 0, 1, 1, 1]),
        cash=100.0,
        fee=0,
        slippage=0,
        stop=0.10,
        trade_size=6.0,
        daily_loss_limit=0.60,
        timestamps=dates,
    )

    assert list(trades["side"]) == ["BUY", "SELL", "BUY"]
    assert list(trades["bar"]) == [1, 3, 6]
