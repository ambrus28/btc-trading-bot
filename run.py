"""Replay the last 24 hours of BTC/USDT 1-minute candles with the strategy and print the results."""
import time
from datetime import datetime, timezone

import strategy
from chart import write_svg
from data import fetch_candles

WARMUP_MIN = 60


def fmt(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M")


def main():
    end = int(time.time() // 60 * 60 * 1000)
    start = end - 24 * 3600 * 1000
    candles = fetch_candles(start - WARMUP_MIN * 60_000, end)
    ws = next(i for i, c in enumerate(candles) if c["t"] >= start)
    cash, trades = strategy.run(candles, ws)

    print(f"BTC/USDT 1m candles from Binance, window {fmt(start)} -> {fmt(end)} UTC ({len(candles) - ws} candles)\n")
    print(f"{'#':>2}  {'buy time':16} {'buy px':>10}  {'sell time':16} {'sell px':>10} {'size BTC':>11} {'fees $':>7} {'P&L $':>9}")
    for k, t in enumerate(trades, 1):
        print(f"{k:>2}  {fmt(t['buy_t']):16} {t['buy_px']:>10.2f}  {fmt(t['sell_t']):16} {t['sell_px']:>10.2f} "
              f"{t['size']:>11.6f} {t['buy_fee'] + t['sell_fee']:>7.2f} {t['pnl']:>+9.2f}")
    bh = 10000 * (1 - strategy.FEE) * candles[-1]["c"] / candles[ws]["o"] * (1 - strategy.FEE)
    profit = cash - 10000
    print(f"\nTrades: {len(trades)}")
    print(f"Final balance: ${cash:,.2f}   (BTC held: 0)")
    print(f"Profit: ${profit:+,.2f} ({profit / 100:+.3f}%)")
    print(f"Buy & hold same 24h: ${bh:,.2f} ({(bh - 10000) / 100:+.3f}%)")
    ok = cash > 10000 and len(trades) >= 5
    write_svg("results.svg", candles[ws:], trades, f"BTC/USDT {fmt(start)} -> {fmt(end)} UTC  |  {len(trades)} trades, {profit:+.2f} USD")
    print(f"\nRules check: profitable={cash > 10000}  >=5 trades={len(trades) >= 5}  flat=True  -> {'PASS' if ok else 'FAIL'}")
    print("Chart written to results.svg")


if __name__ == "__main__":
    main()
