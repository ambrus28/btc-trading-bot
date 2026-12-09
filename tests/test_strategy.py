import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import strategy


def candles(prices):
    return [{"t": i * 60_000, "o": p, "h": p, "l": p, "c": p, "close_t": i * 60_000 + 59_999} for i, p in enumerate(prices)]


class StrategyTest(unittest.TestCase):
    def wave(self, n=1440):
        import math
        return [100 + 3 * math.sin(i / 7) for i in range(n)]

    def test_ends_flat_and_counts_fees(self):
        cash, trades = strategy.run(candles(self.wave()), 60)
        for t in trades:
            self.assertAlmostEqual(t["buy_fee"], t["cost"] * 0.001 / 1.001)
            self.assertAlmostEqual(t["sell_fee"], t["size"] * t["sell_px"] * 0.001)
        self.assertAlmostEqual(cash, 10000 + sum(t["pnl"] for t in trades), places=6)

    def test_fills_at_next_open(self):
        cs = candles(self.wave())
        _, trades = strategy.run(cs, 60)
        self.assertTrue(trades)
        for t in trades:
            self.assertEqual(t["buy_px"], cs[t["i"] + 1]["o"])

    def test_no_look_ahead(self):
        """Changing future prices must not change decisions made before them."""
        p = self.wave()
        cs1 = candles(p)
        cs2 = candles(p[:700] + [x * 1.5 for x in p[700:]])
        _, t1 = strategy.run(cs1, 60)
        _, t2 = strategy.run(cs2, 60)
        early = lambda ts: [(t["buy_t"], t["sell_t"]) for t in ts if t["sell_t"] < 700 * 60_000]
        self.assertEqual(early(t1), early(t2))

    def test_forced_close_at_end(self):
        p = [100.0] * 100 + [90.0] + [89.0] * 5  # dip near the end, never recovers
        cash, trades = strategy.run(candles(p), 30)
        self.assertGreater(len(trades), 0)
        self.assertEqual(trades[-1]["sell_px"], 89.0)


if __name__ == "__main__":
    unittest.main()
