"""Public Binance market data. No account or API key."""
import json, time, urllib.request
import pandas as pd

URL = "https://data-api.binance.vision/api/v3/klines"
HOUR = 3_600_000

def _get(url):
    with urllib.request.urlopen(url, timeout=15) as r:
        return json.load(r)

def hourly_closes(symbol, start_ms, get=_get, now_ms=None):
    """All CLOSED hourly candles since start_ms (paged, 1000 per request)."""
    now_ms = now_ms or int(time.time() * 1000)
    rows = []
    while start_ms < now_ms:
        batch = get(f"{URL}?symbol={symbol}&interval=1h&startTime={start_ms}&limit=1000")
        if not batch:
            break
        rows += [(k[0], float(k[4])) for k in batch if k[6] < now_ms]
        start_ms = batch[-1][0] + HOUR
    return pd.DataFrame(rows, columns=["open_ms", "close"])
