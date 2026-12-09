"""Run the strategy on many past 24h windows (default: last 90 days, every 6 hours) and report the pass rate."""
import sys, time
import strategy
from data import fetch_candles

days = int(sys.argv[1]) if len(sys.argv) > 1 else 90
end = int(time.time() // 60 * 60 * 1000)
cs = fetch_candles(end - (days + 1) * 86400_000, end)
passed = total = 0; pnls = []
for s in range(1440, len(cs) - 1440 + 1, 360):
    cash, trades = strategy.run(cs[s - 60:s + 1440], 60)
    total += 1; pnls.append(cash - 10000)
    passed += cash > 10000 and len(trades) >= 5
pnls.sort()
print(f"{total} windows over {days} days: PASS {passed}/{total} = {passed / total:.0%}")
print(f"P&L per window: median ${pnls[len(pnls) // 2]:+.2f}, mean ${sum(pnls) / len(pnls):+.2f}, worst ${pnls[0]:+.2f}, best ${pnls[-1]:+.2f}")
