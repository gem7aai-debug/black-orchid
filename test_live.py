from live_data import hourly_closes, HOUR

def test_pages_and_drops_open_candle():
    candles = [[i * HOUR, 0, 0, 0, "10", 0, (i + 1) * HOUR - 1] for i in range(1500)]
    def fake(url):
        start = int(url.split("startTime=")[1].split("&")[0])
        return [c for c in candles if c[0] >= start][:1000]
    df = hourly_closes("BTCUSDT", 0, get=fake, now_ms=1499 * HOUR + 5)
    assert len(df) == 1499
