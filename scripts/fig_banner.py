"""Banner: title, one line, a patch of the atlas. Light and dark."""
import pandas as pd
from figlib import *

W, H = 1280, 320


def build(mode):
    c = PAL[mode]
    df = pd.read_parquet(ROOT / "work" / "atlas.parquet").sample(900, random_state=3)
    x0, x1, y0, y1 = 720, 1240, 28, 292
    lx, hx = df.x.quantile([0.02, 0.98]); ly, hy = df.y.quantile([0.02, 0.98])
    out = []
    for r in df.itertuples():
        x = x0 + (min(max(r.x, lx), hx) - lx) / (hx - lx) * (x1 - x0)
        y = y1 - (min(max(r.y, ly), hy) - ly) / (hy - ly) * (y1 - y0)
        foc = r.archetype == "balanced scalper"
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.2" fill="{c["accent"] if foc else c["muted"]}" fill-opacity="{0.85 if foc else 0.3}"/>')
    out.append(f'<text x="48" y="150" font-family="{SERIF}" font-weight="600" font-size="64" fill="{c["ink"]}">Trader Fingerprint</text>')
    out.append(f'<text x="48" y="196" font-family="{SANS}" font-size="20" fill="{c["muted"]}">How a Hyperliquid wallet trades, as a fingerprint:</text>')
    out.append(f'<text x="48" y="224" font-family="{SANS}" font-size="20" fill="{c["muted"]}">archetypes, lost charm, one-hit wonders, same-owner pairs.</text>')
    out.append(f'<line x1="48" y1="250" x2="640" y2="250" stroke="{c["rule"]}"/>')
    out.append(f'<text x="48" y="276" font-family="{SANS}" font-size="14" fill="{c["muted"]}">Research, not advice. Blind-tested. No edge claimed.</text>')
    out.append(note_img("banner-note", mode, 470, 262, 190))
    return "\n".join(out)


if __name__ == "__main__":
    d = ROOT / "docs" / "figures"
    for mode in ("light", "dark"):
        p = d / "src" / f"banner-{mode}.html"
        p.write_text(wrap("banner", "Trader Fingerprint", "Banner with the project name and a patch of the archetype atlas.", W, H, build(mode), mode))
        export(p, d / f"banner-{mode}.png", check=False)
