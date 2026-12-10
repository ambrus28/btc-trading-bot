"""Dip-buying with a daily profit lock.

Each minute, on the candle that just closed:
- If flat: buy when the close is more than Z standard deviations below its N-minute average.
  The first 5 round trips use a tiny probe size; after that, half of cash.
- If long: sell on +TP, -SL, or after HOLD minutes. Once 5 trades are done, also sell as soon as
  selling would leave the balance above start + LOCK (then the day is locked).
- Once 5 round trips are done and the balance is above start + LOCK, stop trading for the day.
Orders fill at the next candle's open, so a decision never uses a price it couldn't have seen.
"""
import math

N = 5             # minutes in the rolling mean / std
Z = 1.5           # buy when close < mean - Z * std
TP = 0.005        # take profit +0.5%
SL = 0.02         # stop loss -2%
HOLD = 180        # max minutes in a trade
PROBE = 0.001     # fraction of cash used for the first 5 trades
FULL = 0.5        # fraction of cash used after that
MIN_TRADES = 5
LOCK = 0.01       # stop for the day once balance > start + LOCK USD (and MIN_TRADES done)
FEE = 0.001


def zscores(closes):
    """z[i] uses closes[i-N+1..i] only."""
    z = [0.0] * len(closes)
    s = s2 = 0.0
    for i, c in enumerate(closes):
        s += c; s2 += c * c
        if i >= N:
            s -= closes[i - N]; s2 -= closes[i - N] ** 2
        if i >= N - 1:
            m = s / N
            v = max(s2 / N - m * m, 0.0)
            z[i] = (c - m) / math.sqrt(v) if v > 0 else 0.0
    return z


def run(candles, window_start, start_cash=10000.0):
    """Replay candles[window_start:] (earlier candles are warmup only). Returns (cash, trades)."""
    closes = [c["c"] for c in candles]
    z = zscores(closes)
    cash, btc, trades, pos = start_cash, 0.0, [], None
    last = len(candles) - 1
    for i in range(window_start, last):
        nxt = candles[i + 1]
        if pos is None:
            if len(trades) >= MIN_TRADES and cash > start_cash + LOCK:
                break  # profit locked for the day
            if z[i] < -Z and i + 1 < last:
                spend = cash * (PROBE if len(trades) < MIN_TRADES else FULL)
                fee = spend * FEE / (1 + FEE)
                btc = (spend - fee) / nxt["o"]
                cash -= spend
                pos = {"buy_t": nxt["t"], "buy_px": nxt["o"], "size": btc, "cost": spend, "buy_fee": fee, "i": i}
        else:
            r = closes[i] / pos["buy_px"] - 1
            locks = len(trades) >= MIN_TRADES - 1 and cash + pos["size"] * closes[i] * (1 - FEE) > start_cash + LOCK
            if locks or r >= TP or r <= -SL or i - pos["i"] >= HOLD:
                cash += _close(pos, nxt["t"], nxt["o"], trades)
                btc, pos = 0.0, None
    if pos is not None:  # force flat at the end of the window
        cash += _close(pos, candles[last]["close_t"] + 1, candles[last]["c"], trades)
    return cash, trades


def _close(pos, t, px, trades):
    gross = pos["size"] * px
    fee = gross * FEE
    pos.update(sell_t=t, sell_px=px, sell_fee=fee, pnl=gross - fee - pos["cost"])
    trades.append(pos)
    return gross - fee
