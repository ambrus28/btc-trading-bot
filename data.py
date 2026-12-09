"""Fetch 1-minute BTC/USDT candles from Binance's public market-data API (no API key)."""
import json
import time
import urllib.request

URL = "https://data-api.binance.vision/api/v3/klines"


def fetch_candles(start_ms, end_ms, symbol="BTCUSDT", interval="1m"):
    """Return closed candles with open_time in [start_ms, end_ms) as dicts, oldest first."""
    out = []
    cursor = start_ms
    while cursor < end_ms:
        q = f"{URL}?symbol={symbol}&interval={interval}&startTime={cursor}&endTime={end_ms - 1}&limit=1000"
        for attempt in range(5):
            try:
                with urllib.request.urlopen(q, timeout=20) as r:
                    rows = json.loads(r.read())
                break
            except Exception:
                if attempt == 4:
                    raise
                time.sleep(2 ** attempt)
        if not rows:
            break
        for k in rows:
            out.append({"t": k[0], "o": float(k[1]), "h": float(k[2]), "l": float(k[3]),
                        "c": float(k[4]), "v": float(k[5]), "close_t": k[6]})
        cursor = rows[-1][0] + 60_000
    # keep only fully closed candles inside the window (no look-ahead into an unfinished minute)
    return [c for c in out if c["close_t"] < end_ms]
