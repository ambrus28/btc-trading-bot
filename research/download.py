import json, sys, time
sys.path.insert(0, ".")
from data import fetch_candles
end = int(time.time() // 60 * 60 * 1000)
c = fetch_candles(end - 90 * 86400_000, end)
json.dump(c, open("research/history_90d.json", "w"))
print(len(c), "candles")
