"""07: smaller probes, lock at any profit, partial size after probes. Daily profit-lock: small probe trades until 5 done, then full size until balance > start+target, then stop."""
import json, math, statistics as st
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

def sim(sig, s, p):
    cash, btc, entry, ei, nt, done = 10000.0, 0.0, 0, 0, 0, False
    end = s + W; spent = 0.0
    for i in range(s, end - 1):
        px = O[i + 1]
        if btc == 0:
            if done or i >= end - 2: continue
            if nt >= 5 and cash > 10000 + p["target"]: done = True; continue
            if sig[i] and (nt < 5 or TRF[p["trend"]][i]):
                frac = p["probe"] if nt < 5 else p["full"]
                spent = cash * frac
                btc = spent / (px * (1 + FEE)); cash -= spent; entry = px; ei = i
        else:
            r = CL[i] / entry - 1
            if p["eqexit"] and nt >= 4 and cash + btc * px * (1 - FEE) > 10000 + p["target"]:
                cash += btc * px * (1 - FEE); btc = 0; nt += 1; done = True; continue
            if r >= p["tp"] or r <= -p["sl"] or i - ei >= p["hold"]:
                cash += btc * px * (1 - FEE); btc = 0; nt += 1
    if btc: cash += btc * CL[end - 1] * (1 - FEE); nt += 1
    return cash, nt

def sma(n):
    s = 0.0; out = [0.0] * N
    for i in range(N):
        s += CL[i]
        if i >= n: s -= CL[i - n]
        out[i] = s / min(i + 1, n)
    return out
TRF = {0: [True] * N}
for ln in (240, 1440):
    m = sma(ln); TRF[ln] = [CL[i] > m[i] for i in range(N)]
starts = list(range(WARM, N - W + 1, 360))
split = WARM + 60 * 1440
train = [s for s in starts if s + W <= split]; test = [s for s in starts if s >= split]
def score(ss, sig, p):
    o = [sim(sig, s, p) for s in ss]
    return sum(b > 10000 and t >= 5 for b, t in o) / len(o), st.mean(b for b, _ in o) - 10000, min(b for b, _ in o) - 10000
res = []
for n in (5, 10, 20):
    z = zscore(n)
    for k in (1.0, 1.5, 2.0):
        sig = [zi < -k for zi in z]
        for tp in (0.003, 0.004, 0.005):
            for sl in (0.01, 0.015, 0.02):
                for probe in (0.001, 0.01):
                    for target in (0.01, 0.1):
                        for full in (0.5, 1.0):
                            p = dict(n=n, z=k, tp=tp, sl=sl, hold=180, probe=probe, target=target, eqexit=True, trend=0, full=full)
                            res.append((score(train, sig, p), p, sig))
res.sort(key=lambda r: (-r[0][0], -r[0][1]))
for tr, p, sig in res[:15]:
    te = score(test, sig, p)
    print(f"TRAIN pass={tr[0]:.0%} avg={tr[1]:6.1f} worst={tr[2]:7.1f} | TEST pass={te[0]:.0%} avg={te[1]:6.1f} worst={te[2]:7.1f} | {p}")
