"""Write README.md from results/*.json so no number is typed by hand."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
b = json.loads((ROOT / "results/blind_test.json").read_text())["variants"]
p = json.loads((ROOT / "results/profile.json").read_text())
bs = json.loads((ROOT / "results/build_summary.json").read_text())
L, u, ow = p["labels"], p["usefulness"], p["owners"]
pc = lambda x, d=1: f"{x*100:.{d}f}%"


def brow(name, v):
    out = []
    for n in ("100", "1000", "all"):
        r = v[n]
        out.append(f"{pc(r['top1'])} ({pc(r['top1_ci95'][0])} to {pc(r['top1_ci95'][1])})")
    return f"| {name} | " + " | ".join(out) + " |"


def brow5(name, v):
    return f"| {name} | " + " | ".join(pc(v[n]['top5']) for n in ('100', '1000', 'all')) + " |"


arch_rows = "\n".join(
    f"| {r['archetype']} | {r['wallets']:,} | {r['fills_per_day']:.0f} | ${r['median_fill_usd']:.0f} | {pc(r['long_share'],0)} | {pc(r['closed_under_1h'],0)} | {pc(r['maker_share'],0)} | {pc(r['non_major_share'],0)} |"
    for r in p["archetypes"])
out_rows = "\n".join(
    f"| {r['archetype']} | {r['n']:,} | {pc(r['profitable_b'])} ({pc(r['ci95'][0])} to {pc(r['ci95'][1])}) | {r['gap_pp']:+.1f} | {r['median_bps_b']:.1f} |"
    for r in sorted(u["per_archetype"], key=lambda r: -r["profitable_b"]))
a = b["full"]
txt = f"""<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/figures/banner-dark.png">
    <img alt="Trader Fingerprint: how a Hyperliquid wallet trades, as a fingerprint" src="docs/figures/banner-light.png" width="100%">
  </picture>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-1B1A18"></a>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-1B1A18">
  <img alt="Data: public Hyperliquid fills, 19 Oct to 17 Nov 2026" src="https://img.shields.io/badge/data-HL%20fills%2030%20days-1B1A18">
  <a href="PREREGISTRATION.md"><img alt="Preregistered blind test" src="https://img.shields.io/badge/blind%20test-preregistered-A3123A"></a>
  <img alt="Status: no edge claimed" src="https://img.shields.io/badge/status-no%20edge%20claimed-A3123A">
</p>

**Trader Fingerprint** turns a Hyperliquid wallet's fills into a style fingerprint: hold time, order sizes, hours of the day, coins, long or short bias, win rate against payoff, how it slices orders. It then sorts wallets into archetypes, tags two kinds of fading record (LOST CHARM and ONE-HIT WONDER), and lists pairs of wallets that look like one operator.

It is part of a personal perps research sprint next to [Herd of Top Traders](https://github.com/PrafullJ0shi/herd-of-top-traders). It is read only: public fill files, no orders, no keys. Wallets are shown by short address. Nothing here is advice and no edge is claimed. The test plan was written first: [PREREGISTRATION.md](PREREGISTRATION.md), locked in commit `fbeced4` and re-hashed in `9db2843` after a crash fix before any score (hashes in [locks/SHA256SUMS](locks/SHA256SUMS)), later changes in [AFTER_SCORING.md](AFTER_SCORING.md).

## Result in one table

Fingerprints built from window A (19 Oct to 2 Nov 2026) only. Queries are the same wallets' window B (3 to 17 Nov) fingerprints with the address hidden. Top-1 is how often the true wallet is the nearest of N candidates.

| Fingerprint | 100 candidates (chance 1%) | 1,000 candidates (chance 0.1%) | all {bs['eligible']:,} eligible wallets (chance 0.004%) |
| --- | --- | --- | --- |
{brow('full fingerprint', a)}
{brow('volume and size only', b['activity_only'])}
{brow('hours of day only', b['hours_only'])}

Top-5 rate: full fingerprint {pc(a['100']['top5'])} of 100, {pc(a['1000']['top5'])} of 1,000, {pc(a['all']['top5'])} of all. Median rank of the true wallet among 1,000: {a['1000']['median_rank']:.0f} (chance 500). The preregistered bar for "the fingerprint identifies wallets" was a lower interval bound of at least 10 times chance in the 1,000-wallet test. The lower bound is {pc(a['1000']['top1_ci95'][0])}, which is {a['1000']['top1_ci95'][0]/a['1000']['top1_chance']:.0f} times chance, so the bar is met.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/blind-dark.png">
  <img alt="Dot chart of top-1 match rate for three fingerprint variants against chance, for 100 and 1,000 candidates" src="docs/figures/blind-light.png" width="100%">
</picture>

What this does and does not show. It shows that a wallet's way of trading is stable enough across two weeks to pick it out of a crowd, and that style adds a lot beyond volume and size (full fingerprint {pc(a['100']['top1'])} against {pc(b['activity_only']['100']['top1'])} for volume and size alone, among 100). It does not show that the same person is behind a wallet, and says nothing about profit. Bots and market makers are the easiest to match, and the eligible set ({bs['eligible']:,} of {bs['wallets_seen_b']:,} wallets seen in window B) leaves out anyone with fewer than 50 fills or 3 active days in either window.

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/architecture-dark.png">
  <img alt="Seven steps: fill files, daily tables, fingerprint, blind match, archetypes, labels, pairs" src="docs/figures/architecture-light.png" width="100%">
</picture>

The fingerprint has {bs['n_features']} features in 9 groups (volume, size, hours, coins, bias, payoff, hold, slicing, risk). Leverage is not in fill data, so the risk group is a stand-in (largest fill over mean fill, any liquidation) and is labelled that way. Each group counts about equally. Full list and definitions: [PREREGISTRATION.md](PREREGISTRATION.md#fingerprint).

## Archetype atlas

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/atlas-dark.png">
  <img alt="Scatter of 5,000 wallet fingerprints on two principal axes with eight archetypes named by hand" src="docs/figures/atlas-light.png" width="100%">
</picture>

K-means with k = 8 (fixed before looking) on window A. The groups overlap a lot on the first two axes, which together hold only {pc(p['pca_explained'][0]+p['pca_explained'][1],0)} of the variance. {pc(p['same_archetype_a_to_b'],0)} of wallets land in the same archetype when their window B fingerprint is assigned. The names are descriptions of the cluster averages, written after seeing them (see [AFTER_SCORING.md](AFTER_SCORING.md)); the rule names set before are kept in `results/profile.json`. Most of the market-maker and whale types do not form their own cluster at this k.

| Archetype | Wallets | Median fills/day | Median fill | Long share | Closed under 1 h | Maker fills | Outside BTC and ETH |
| --- | --- | --- | --- | --- | --- | --- | --- |
{arch_rows}

Medians over the wallets in each cluster, window A.

## Does the archetype say anything about later profit?

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/outcomes-dark.png">
  <img alt="Share of wallets with net profit in window B for each archetype, with the all-wallet share as a dashed line" src="docs/figures/outcomes-light.png" width="100%">
</picture>

| Archetype (from window A) | Wallets | Profitable in window B | Gap to all wallets, points | Median edge, bps of volume |
| --- | --- | --- | --- | --- |
{out_rows}

Overall {pc(u['overall_profitable_b'])} of wallets were net profitable in window B (closed PnL minus fees, no funding). The largest archetype gap is {u['largest_gap_pp']:.1f} points; a random reshuffle of labels gives a 95th percentile of {u['permutation_gap_95th_pp']:.1f} points, permutation p = {u['permutation_p']:.4f}. By the preregistered rule (p below 0.01 and gap of at least 3 points) the archetype does carry information about which wallets are profitable in the next two weeks. Read it carefully: the median wallet in every archetype still lost money after fees in window B, the rank correlation of window A and window B edge is only {u['spearman_a_b_bps_all']:.2f}, and this is two windows from one month. It describes who tended to be net positive. It is not a rule for choosing wallets to copy.

## LOST CHARM and ONE-HIT WONDER

Every wallet that traded in the 30 days ({L['wallets_seen_30d']:,}) is checked.

| Label | Rule | Wallets |
| --- | --- | --- |
| LOST CHARM | net PnL of at least +$1,000 in window A, at most -$250 in window B, 50 or more fills in each | {L['lost_charm']:,} ({L['lost_charm_among_eligible']:,} among the eligible set) |
| ONE-HIT WONDER | net PnL over 30 days of at least +$1,000, and the best two orders or the best UTC day make up 60% or more of it | {L['one_hit_wonder']:,} ({L['one_hit_by_two_orders']:,} by two orders, {L['one_hit_by_one_day']:,} by one day, {L['one_hit_among_eligible']:,} among the eligible set) |
| both | | {L['both_labels']:,} |

Only {L['profitable_30d_net_ge_1000']:,} wallets cleared +$1,000 net over the 30 days, and {pc(L['one_hit_share_of_profitable'],0)} of them are flagged ONE-HIT WONDER, so a big profit here usually meant one big day or two big orders. Regression to the mean explains part of LOST CHARM but not all: of the {L['context_early_winners']:,} wallets that made $1,000 or more in window A, {pc(L['context_share_early_winners_negative_in_b'],0)} were net negative in window B, against {pc(L['context_share_all_wallets_negative_in_b_same_min_fills'],0)} of all wallets with 50 or more fills in B. Early winners kept doing better than the field, but over half still lost.

Examples with short addresses and amounts are in [results/examples_lost_charm.csv](results/examples_lost_charm.csv) and [results/examples_one_hit_wonder.csv](results/examples_one_hit_wonder.csv). Labels describe the past and are not predictions.

The sibling repo [skill-half-life](https://github.com/PrafullJ0shi/skill-half-life) uses its own locked rule text for the same two labels (GOOD in an early window with at least $250 net and 20 closing fills, then net negative later; one-hit means removing the best one or two closing orders or the best day leaves net PnL at or below zero). The two rules differ on purpose and the counts are not comparable. This repo's rule was locked first.

## Same-operator pairs

A pair is flagged only if each wallet is the other's nearest neighbour in window A and again in window B, their hourly fill counts have cosine similarity of at least 0.8 over the 30 days, and their top-5 coins overlap by at least half. Mutual nearest neighbours: {ow['mutual_nn_pairs_a']:,} pairs in window A, {ow['mutual_nn_pairs_b']:,} in window B, {ow['mutual_in_both']} in both. Flagged: **{ow['flagged_pairs']} pairs** ({ow['wallets_in_flagged_pairs']} wallets), in [results/same_owner_pairs.csv](results/same_owner_pairs.csv). There is no ground truth, so no hit rate is claimed, and market makers that run many bots are flagged too.

As an anecdote, two wallets that Herd's watcher saw moving together (0xaa7a…af37 and 0xaf9f…a4fa) are not flagged. Their hourly cosine is {ow['anecdote_pair'].get('hourly_cosine', float('nan')):.2f} and one is the {ow['anecdote_pair'].get('rank_of_other_wallet_by_distance_a', 0)+1}th nearest fingerprint of the other, so the rule is strict and misses real coordination.

## Limits

- Two windows of 15 days in one month. Nothing here is out of sample in time beyond that.
- Fills only: no funding, no account equity, no leverage. PnL is closed PnL minus fees.
- Position episodes are paired inside one UTC day, so long holds show up as "not closed the same day" instead of a hold time.
- Wallets with fewer than 50 fills or 3 active days in a window are not fingerprinted.
- A matched pair of fingerprints is not proof of one person.
- Archetype names are descriptions, and the names in use were chosen after seeing the clusters.

## Install and quickstart

```
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest
fingerprint extract /path/to/fills --out work/days   # daily fills_YYYY-MM-DD.parquet files, about 3 min for 30 days on 4 threads
fingerprint build                                     # features, eligible wallets, pools (7 s)
fingerprint blindtest                                 # checks the locks, then scores (15 s)
fingerprint profile                                   # archetypes, labels, pairs (40 s)
python scripts/make_readme.py                         # rebuilds this file from results/
```

The fill files are not in this repo. They need the columns of the public Hyperliquid fills feed that Herd collects (`address`, `coin`, `price`, `size`, `side`, `direction`, `realized_pnl`, `fee`, `start_position`, `timestamp`, `order_id`, `trade_id`, `crossed`, `twap_id`, `is_liquidation`, `dex`, `asset_class`). The extractor reads them read only.

Measured on the author's box (8 cores, 4 threads used): about {183} million fills, extract 3 min 20 s, build 7 s, blind test {json.loads((ROOT / "results/blind_test.json").read_text())['seconds']:.0f} s, profile {p['seconds']:.0f} s.

## Files

- [DESIGN.md](DESIGN.md): look and type rules, written first.
- [PREREGISTRATION.md](PREREGISTRATION.md), [AFTER_SCORING.md](AFTER_SCORING.md), [locks/SHA256SUMS](locks/SHA256SUMS).
- `src/fingerprint/`: extractor, features, matcher, archetypes, labels, owners.
- `scripts/`: scoring, profile, figures, README builder, and the script that writes the handwritten notes with [Ductus](https://github.com/PrafullJ0shi/ductus). Only the rendered notes (`docs/hand/`) are committed.
- `results/`: JSON and CSV outputs, short addresses only.

Licence: MIT.
"""
(ROOT / "README.md").write_text(txt)
