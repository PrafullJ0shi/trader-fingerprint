"""Four figures: architecture, atlas, blind test, archetype outcomes. Light and dark."""
import json
import numpy as np
import pandas as pd
from figlib import *

NOTE_KEY = {"balanced swing": "a1", "intraday": "a2", "majors-heavy intraday": "a3", "swing": "a4",
            "active passive balanced swing": "a5", "active intraday": "a6", "balanced scalper": "a7", "active swing": "a8"}
FOCAL = "balanced scalper"
F = lambda name, body, mode, w, h, t, d: None


def txt(x, y, s, c, size=12, weight=400, anchor="start", fill=None, serif=False):
    fam = SERIF if serif else SANS
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{fam}" font-weight="{weight}" font-size="{size}" fill="{fill or c["muted"]}">{s}</text>'


def save(slug, title, desc, w, h, build, check_first=True):
    d = ROOT / "docs" / "figures"
    (d / "src").mkdir(parents=True, exist_ok=True)
    for mode in ("light", "dark"):
        html = wrap(slug, title, desc, w, h, build(mode), mode)
        p = d / "src" / f"{slug}-{mode}.html"
        p.write_text(html)
        export(p, d / f"{slug}-{mode}.png", check=(mode == "light"))


# ---------------------------------------------------------------- 1 architecture
def arch(mode):
    c = PAL[mode]
    NODES = [("Fill files", "daily parquet,", "read only", False), ("Daily tables", "per wallet,", "day and coin", False),
             ("Fingerprint", "one window,", "9 style groups", True), ("Blind match", "100 and 1,000", "hidden wallets", True),
             ("Archetypes", "k-means, k = 8,", "named by rule", False), ("Labels", "lost charm,", "one-hit wonder", False),
             ("Pairs", "same-operator", "candidates", False)]
    NW, NH, GAP, X0, Y0 = 140, 88, 28, 28, 56
    out = []
    for i in range(6):
        x1 = X0 + i * (NW + GAP) + NW
        y = Y0 + NH // 2
        out.append(f'<line x1="{x1}" y1="{y}" x2="{x1 + GAP}" y2="{y}" stroke="{c["muted"]}" stroke-width="1.25" marker-end="url(#arch-ar)"/>')
    for i, (name, a, b, focal) in enumerate(NODES):
        x = X0 + i * (NW + GAP)
        out.append(f'<rect x="{x}" y="{Y0}" width="{NW}" height="{NH}" rx="6" fill="{c["tint"] if focal else c["paper"]}" stroke="{c["accent"] if focal else c["ink"]}" stroke-width="{1.5 if focal else 1}"/>')
        out.append(txt(x + NW // 2, Y0 + 32, name, c, 16, 600, "middle", c["ink"]))
        out.append(txt(x + NW // 2, Y0 + 54, a, c, 12, 400, "middle"))
        out.append(txt(x + NW // 2, Y0 + 72, b, c, 12, 400, "middle"))
        out.append(txt(x, Y0 - 16, str(i + 1), c, 12, 600, fill=c["accent"] if focal else c["muted"]))
    out.append(note_img("arch-fp", mode, X0 + 2 * (NW + GAP) - 8, Y0 + NH + 24, 170))
    out.append(note_img("arch-blind", mode, X0 + 3 * (NW + GAP) + 24, Y0 + NH + 24, 190))
    out.append(txt(X0, 252, "Accent: the two steps the identity test depends on. Profit never enters the fingerprint.", c))
    return "\n".join(out)


# ---------------------------------------------------------------- 2 atlas
def atlas(mode):
    c = PAL[mode]
    df = pd.read_parquet(ROOT / "work" / "atlas.parquet")
    prof = json.loads((ROOT / "results" / "profile.json").read_text())
    ev = prof.get("pca_explained", [0.135, 0.107])
    W_, H_, L, R, T, B = 1200, 760, 72, 40, 40, 72
    lo_x, hi_x = df.x.quantile([0.005, 0.995]); lo_y, hi_y = df.y.quantile([0.005, 0.995])
    sx = lambda v: L + (min(max(v, lo_x), hi_x) - lo_x) / (hi_x - lo_x) * (W_ - L - R)
    sy = lambda v: H_ - B - (min(max(v, lo_y), hi_y) - lo_y) / (hi_y - lo_y) * (H_ - T - B)
    s = df.sample(5000, random_state=7)
    out = [f'<line x1="{L}" y1="{H_-B}" x2="{W_-R}" y2="{H_-B}" stroke="{c["rule"]}"/>', f'<line x1="{L}" y1="{T}" x2="{L}" y2="{H_-B}" stroke="{c["rule"]}"/>']
    for r in s.itertuples():
        foc = r.archetype == FOCAL
        out.append(f'<circle cx="{sx(r.x):.1f}" cy="{sy(r.y):.1f}" r="2" fill="{c["accent"] if foc else c["muted"]}" fill-opacity="{0.8 if foc else 0.28}"/>')
    out.append(txt((L + W_ - R) / 2, H_ - 28, f"First principal axis, {ev[0]*100:.1f}% of fingerprint variance", c, 12, anchor="middle"))
    out.append(f'<text transform="translate(26,{(T+H_-B)/2}) rotate(-90)" text-anchor="middle" font-family="{SANS}" font-size="12" fill="{c["muted"]}">Second principal axis, {ev[1]*100:.1f}%</text>')
    cen = df.groupby("archetype")[["x", "y"]].median()
    taken = []
    for nm, r in cen.iterrows():
        k = NOTE_KEY[nm]
        from PIL import Image
        im = Image.open(ROOT / "docs" / "hand" / f"{k}-{mode}.png")
        h = 24
        w = round(h * im.width / im.height)
        x, y = sx(r.x) - w / 2, sy(r.y) - h - 10
        for (tx, ty, tw, th) in taken:  # nudge up if it overlaps an earlier label
            if abs(x - tx) < (w + tw) / 2 and abs(y - ty) < h + 4:
                y = ty - h - 6
        x = min(max(x, L + 4), W_ - R - w)
        taken.append((x, y, w, h))
        out.append(f'<rect x="{round(x)-3}" y="{round(y)-2}" width="{w+6}" height="{h+4}" fill="{c["paper"]}" fill-opacity="0.85"/>')
        out.append(note_img(k, mode, round(x), round(y), w))
        out.append(f'<circle cx="{sx(r.x):.1f}" cy="{sy(r.y):.1f}" r="4" fill="none" stroke="{c["accent"] if nm == FOCAL else c["ink"]}" stroke-width="1.5"/>')
    out.append(note_img("atlas-note", mode, W_ - R - 250, H_ - B - 46, 240))
    out.append(txt(L, 22, f"Fig. 2  Archetype atlas: 5,000 of {len(df):,} wallets, window A fingerprints. Rings mark the median wallet of each archetype.", c, 12))
    return "\n".join(out)


# ---------------------------------------------------------------- 3 blind test
def blind(mode):
    c = PAL[mode]
    bt = json.loads((ROOT / "results" / "blind_test.json").read_text())["variants"]
    rows = []
    W_, H_ = 1200, 520
    L, R = 250, 60
    sx = lambda v: L + np.log10(v / 0.0003) / np.log10(1.0 / 0.0003) * (W_ - L - R)
    out = []
    for t in (0.001, 0.01, 0.1, 1.0):
        x = sx(t)
        out.append(f'<line x1="{x:.1f}" y1="64" x2="{x:.1f}" y2="{H_-76}" stroke="{c["rule"]}" stroke-width="1"/>')
        out.append(txt(x, H_ - 54, f"{t*100:g}%", c, 12, anchor="middle"))
    out.append(txt((L + W_ - R) / 2, H_ - 24, "Share of queries whose true wallet ranks first (log scale)", c, 12, anchor="middle"))
    y = 88
    for n, label in (("100", "100 candidates"), ("1000", "1,000 candidates")):
        out.append(txt(28, y + 4, label, c, 14, 600, fill=c["ink"]))
        y += 28
        for v, vl, foc in (("full", "full fingerprint", True), ("activity_only", "volume and size only", False), ("hours_only", "hours of day only", False)):
            r = bt[v][n]
            yy = y
            lo, hi = r["top1_ci95"]
            col = c["accent"] if foc else c["ink"]
            out.append(txt(L - 12, yy + 4, vl, c, 12, anchor="end"))
            out.append(f'<line x1="{sx(max(lo,3e-4)):.1f}" y1="{yy}" x2="{sx(hi):.1f}" y2="{yy}" stroke="{col}" stroke-width="1.5"/>')
            out.append(f'<circle cx="{sx(r["top1"]):.1f}" cy="{yy}" r="5" fill="{col}"/>')
            out.append(txt(sx(hi) + 10, yy + 4, f'{r["top1"]*100:.1f}%', c, 12, 600, fill=col))
            y += 26
        ch = bt["full"][n]["top1_chance"]
        out.append(f'<line x1="{sx(ch):.1f}" y1="{y-90}" x2="{sx(ch):.1f}" y2="{y-4}" stroke="{c["muted"]}" stroke-width="1" stroke-dasharray="3 3"/>')
        out.append(txt(sx(ch) + 6, y - 6, f"chance {ch*100:g}%", c, 12))
        y += 28
    out.append(note_img("blind-chance", mode, L + 30, 98, 170))
    out.append(note_img("blind-activity", mode, L + 62, 224, 190))
    out.append(txt(28, 28, "Fig. 3  Blind test: window-B fingerprints with names hidden, matched to window-A fingerprints. Dot: mean over pools. Line: 95% interval.", c, 12))
    return "\n".join(out), W_, H_


# ---------------------------------------------------------------- 4 archetype outcomes
def outcomes(mode):
    c = PAL[mode]
    u = json.loads((ROOT / "results" / "profile.json").read_text())["usefulness"]
    per = sorted(u["per_archetype"], key=lambda r: r["profitable_b"])
    W_, H_ = 1200, 460
    L, R = 300, 60
    sx = lambda v: L + v / 0.6 * (W_ - L - R)
    out = []
    for t in (0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6):
        x = sx(t)
        out.append(f'<line x1="{x:.1f}" y1="64" x2="{x:.1f}" y2="{H_-76}" stroke="{c["rule"]}" stroke-width="1"/>')
        out.append(txt(x, H_ - 54, f"{t*100:.0f}%", c, 12, anchor="middle"))
    out.append(txt((L + W_ - R) / 2, H_ - 24, "Share of wallets with net profit in window B, by window-A archetype (95% Wilson interval)", c, 12, anchor="middle"))
    ov = u["overall_profitable_b"]
    out.append(f'<line x1="{sx(ov):.1f}" y1="64" x2="{sx(ov):.1f}" y2="{H_-76}" stroke="{c["muted"]}" stroke-width="1" stroke-dasharray="3 3"/>')
    out.append(txt(sx(ov) + 6, 60, f"all wallets {ov*100:.1f}%", c, 12))
    for i, r in enumerate(per):
        y = 96 + i * 38
        foc = r["archetype"] == FOCAL
        col = c["accent"] if foc else c["ink"]
        out.append(txt(L - 12, y + 4, f'{r["archetype"]}  (n = {r["n"]:,})', c, 12, anchor="end", fill=c["ink"]))
        out.append(f'<line x1="{sx(r["ci95"][0]):.1f}" y1="{y}" x2="{sx(r["ci95"][1]):.1f}" y2="{y}" stroke="{col}" stroke-width="1.5"/>')
        out.append(f'<circle cx="{sx(r["profitable_b"]):.1f}" cy="{y}" r="5" fill="{col}"/>')
        out.append(txt(sx(r["ci95"][1]) + 10, y + 4, f'{r["profitable_b"]*100:.1f}%', c, 12, 600, fill=col))
    out.append(txt(28, 28, f"Fig. 4  Window-B profit share by archetype. Permutation p = {u['permutation_p']:.4f}. Median wallet still loses money in every archetype.", c, 12))
    return "\n".join(out), W_, H_


if __name__ == "__main__":
    save("architecture", "How Trader Fingerprint works", "Seven steps from daily fill files to archetypes, labels and same-operator pairs, with a blind identity test.", 1240, 280, arch)
    save("atlas", "Archetype atlas", "Scatter of wallet fingerprints on two principal axes with the eight archetypes named by hand.", 1200, 760, atlas)
    # blind and outcomes return (body, w, h)
    for slug, fn, title, desc in (("blind", blind, "Blind identity test", "Top-1 match rate against chance for three fingerprint variants."),
                                  ("outcomes", outcomes, "Archetype outcomes", "Share of wallets profitable in window B for each archetype.")):
        _, w, h = fn("light")
        save(slug, title, desc, w, h, lambda m, fn=fn: fn(m)[0])
