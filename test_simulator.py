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
