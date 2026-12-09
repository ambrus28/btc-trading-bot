"""Write an SVG of the 24h price with buy (green) and sell (red) points. No dependencies."""


def write_svg(path, candles, trades, title):
    w, h, pad = 1000, 420, 50
    ts = [c["t"] for c in candles]; ps = [c["c"] for c in candles]
    t0, t1, lo, hi = ts[0], ts[-1], min(ps), max(ps)
    x = lambda t: pad + (t - t0) / (t1 - t0) * (w - 2 * pad)
    y = lambda p: h - pad - (p - lo) / (hi - lo) * (h - 2 * pad)
    line = " ".join(f"{x(t):.1f},{y(p):.1f}" for t, p in zip(ts, ps))
    dots = []
    for t in trades:
        dots.append(f'<circle cx="{x(t["buy_t"]):.1f}" cy="{y(t["buy_px"]):.1f}" r="5" fill="#16a34a"/>')
        dots.append(f'<circle cx="{x(min(t["sell_t"], t1)):.1f}" cy="{y(t["sell_px"]):.1f}" r="5" fill="#dc2626"/>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" font-family="sans-serif" font-size="13">
<rect width="{w}" height="{h}" fill="white"/>
<text x="{pad}" y="28" font-size="16" font-weight="bold">{title}</text>
<text x="{w - pad}" y="28" text-anchor="end"><tspan fill="#16a34a">● buy</tspan>  <tspan fill="#dc2626">● sell</tspan></text>
<text x="{pad - 6}" y="{y(hi) + 4:.0f}" text-anchor="end" fill="#666">{hi:,.0f}</text>
<text x="{pad - 6}" y="{y(lo) + 4:.0f}" text-anchor="end" fill="#666">{lo:,.0f}</text>
<polyline points="{line}" fill="none" stroke="#2563eb" stroke-width="1.2"/>
{chr(10).join(dots)}
</svg>'''
    open(path, "w").write(svg)
