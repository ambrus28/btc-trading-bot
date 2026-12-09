"""Walk-forward search: limit-order dip buying with regime filters. Train = first 60d, test = last 30d."""
import json, math, statistics as st, sys
FEE = 0.001
C = json.load(open("research/history_90d.json"))
N = len(C); W = 1440; WARM = 1440
O = [c["o"] for c in C]; H = [c["h"] for c in C]; L = [c["l"] for c in C]; CL = [c["c"] for c in C]

def roll(n):
    s = s2 = 0.0; m = [0.0]*N; sd = [0.0]*N
    for i in range(N):
        s += CL[i]; s2 += CL[i]**2
        if i >= n: s -= CL[i-n]; s2 -= CL[i-n]**2
        k = min(i+1, n); mu = s/k; m[i] = mu; sd[i] = math.sqrt(max(s2/k - mu*mu, 0))
    return m, sd

def sim(s, p, M, SD, TR):
    """Flat: post buy limit at M-z*SD (if regime ok); fills on next candle if low touches it.
    Long: sell limit at entry*(1+tp) (intrabar); stop/time exit on close -> next open."""
    cash, btc, entry, ei, nt = 10000.0, 0.0, 0.0, 0, 0
    end = s + W
    for i in range(s, end - 2):
        j = i + 1
        if btc == 0:
            if TR[i] and SD[i] > 0:
                lim = M[i] - p["z"]*SD[i]
                if L[j] <= lim:
                    px = min(lim, O[j]); btc = cash/(px*(1+FEE)); cash = 0; entry = px; ei = j
        else:
            tgt = entry*(1+p["tp"])
            if j > ei and H[j] >= tgt:
                cash = btc*max(tgt, O[j])*(1-FEE); btc = 0; nt += 1; continue
            if CL[i]/entry - 1 <= -p["sl"] or i - ei >= p["hold"]:
                cash = btc*O[j]*(1-FEE); btc = 0; nt += 1
    if btc: cash = btc*CL[end-1]*(1-FEE); nt += 1
    return cash, nt

regimes = {}
for ln in (240, 720, 1440):
    lm, _ = roll(ln)
    regimes[f"above{ln}"] = [CL[i] > lm[i] for i in range(N)]
    regimes[f"slopeup{ln}"] = [i >= 60 and lm[i] > lm[i-60] for i in range(N)]
regimes["none"] = [True]*N

starts = list(range(WARM, N - W + 1, 360))
split = WARM + 60*1440
train = [s for s in starts if s + W <= split]; test = [s for s in starts if s >= split]
def score(outs):
    return (sum(b > 10000 and t >= 5 for b, t in outs)/len(outs), st.mean(b for b,_ in outs)-10000, st.mean(t for _,t in outs))
res = []
for n in (30, 60, 120, 240):
    M, SD = roll(n)
    for rn, TR in regimes.items():
        for z in (1.5, 2.0, 2.5, 3.0):
            for tp in (0.002, 0.003, 0.005, 0.008):
                for sl in (0.005, 0.01, 0.02):
                    for hold in (60, 240, 720):
                        p = dict(n=n, reg=rn, z=z, tp=tp, sl=sl, hold=hold)
                        tr = score([sim(s, p, M, SD, TR) for s in train])
                        res.append((tr, p, M, SD, TR))
res.sort(key=lambda r: (-r[0][0], -r[0][1]))
bh = lambda ss: sum(CL[s+W-1] > O[s] for s in ss)/len(ss)
print(f"train windows {len(train)} (B&H up {bh(train):.0%}), test windows {len(test)} (B&H up {bh(test):.0%})")
for tr, p, M, SD, TR in res[:20]:
    te = score([sim(s, p, M, SD, TR) for s in test])
    print(f"TRAIN pass={tr[0]:.0%} avg={tr[1]:6.1f} tr={tr[2]:4.1f} | TEST pass={te[0]:.0%} avg={te[1]:6.1f} tr={te[2]:4.1f} | {p}")
