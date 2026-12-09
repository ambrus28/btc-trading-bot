import json, itertools, math, statistics as st
from collections import deque
FEE = 0.001
C = json.load(open("research/history_90d.json"))
N = len(C); W = 1440; WARM = 240
O = [c["o"] for c in C]; H = [c["h"] for c in C]; CL = [c["c"] for c in C]

def zscore(n):
    s = s2 = 0.0; z = [0.0] * N
    for i in range(N):
        s += CL[i]; s2 += CL[i] ** 2
        if i >= n: s -= CL[i - n]; s2 -= CL[i - n] ** 2
        if i >= n - 1:
            m = s / n; v = max(s2 / n - m * m, 0)
            z[i] = (CL[i] - m) / math.sqrt(v) if v > 0 else 0
    return z

def sma(n):
    s = 0.0; out = [0.0] * N
    for i in range(N):
        s += CL[i]
        if i >= n: s -= CL[i - n]
        out[i] = s / min(i + 1, n)
    return out

def prior_high(n):  # max high of candles i-n..i-1
    dq = deque(); out = [math.inf] * N
    for i in range(N):
        while dq and dq[0] <= i - n - 1: dq.popleft()
        if i >= n: out[i] = H[dq[0]]
        while dq and H[dq[-1]] <= H[i]: dq.append(i) if False else dq.pop()
        dq.append(i)
    return out

def sim(sig, s, p):
    cash, btc, entry, ent_i, peak, nt = 10000.0, 0.0, 0, 0, 0, 0
    end = s + W
    for i in range(s, end - 1):
        px = O[i + 1]
        if btc == 0:
            if sig[i] and i < end - 2:
                btc = cash / (px * (1 + FEE)); entry = px; ent_i = i; peak = CL[i]; cash = 0
        else:
            peak = max(peak, H[i]); r = CL[i] / entry - 1
            if r >= p["tp"] or r <= -p["sl"] or i - ent_i >= p["hold"] or (p["trail"] and CL[i] < peak * (1 - p["trail"])):
                cash = btc * px * (1 - FEE); btc = 0; nt += 1
    if btc: cash = btc * CL[end - 1] * (1 - FEE); nt += 1
    return cash, nt

signals = {}
long = sma(240)
for n in (20, 60, 120):
    z = zscore(n)
    for k in (1.5, 2.0, 2.5, 3.0):
        signals[f"meanrev n={n} z={k}"] = [zi < -k for zi in z]
        signals[f"trenddip n={n} z={k}"] = [zi < -k and CL[i] > long[i] for i, zi in enumerate(z)]
for n in (30, 60, 240):
    ph = prior_high(n)
    for b in (0.0, 0.001):
        signals[f"breakout n={n} buf={b}"] = [CL[i] > ph[i] * (1 + b) for i in range(N)]
        signals[f"trendbreak n={n} buf={b}"] = [CL[i] > ph[i] * (1 + b) and CL[i] > long[i] for i in range(N)]

exits = [dict(tp=tp, sl=sl, hold=h, trail=tr) for tp in (0.003, 0.005, 0.01, 0.02) for sl in (0.003, 0.006, 0.01, 0.02)
         for h in (30, 120, 360) for tr in (0, 0.004)]
starts = list(range(WARM, N - W + 1, 360))
split = WARM + 60 * 1440
train = [s for s in starts if s + W <= split]; test = [s for s in starts if s >= split]
def score(ss, sig, p):
    outs = [sim(sig, s, p) for s in ss]
    return sum(1 for b, t in outs if b > 10000 and t >= 5) / len(outs), st.mean(b for b, _ in outs) - 10000, st.mean(t for _, t in outs)
res = []
for name, sig in signals.items():
    for p in exits:
        res.append((score(train, sig, p), name, p, sig))
res.sort(key=lambda r: (-r[0][0], -r[0][1]))
bh = lambda ss: sum(CL[s + W - 1] > O[s] for s in ss) / len(ss)
print(f"train {len(train)} (B&H up {bh(train):.0%}) test {len(test)} (B&H up {bh(test):.0%})")
for tr, name, p, sig in res[:20]:
    te = score(test, sig, p)
    print(f"TRAIN pass={tr[0]:.0%} avg={tr[1]:6.1f} tr={tr[2]:4.1f} | TEST pass={te[0]:.0%} avg={te[1]:6.1f} tr={te[2]:4.1f} | {name} {p}")
