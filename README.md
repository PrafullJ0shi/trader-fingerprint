<p align="center">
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

| Fingerprint | 100 candidates (chance 1%) | 1,000 candidates (chance 0.1%) | all 24,082 eligible wallets (chance 0.004%) |
| --- | --- | --- | --- |
| full fingerprint | 53.5% (52.0% to 55.1%) | 32.7% (32.1% to 33.3%) | 14.6% (14.2% to 15.0%) |
| volume and size only | 23.3% (22.3% to 24.4%) | 7.6% (7.0% to 8.3%) | 1.2% (1.1% to 1.4%) |
| hours of day only | 10.4% (9.7% to 11.1%) | 3.0% (2.6% to 3.3%) | 0.6% (0.5% to 0.7%) |

Top-5 rate: full fingerprint 76.0% of 100, 51.2% of 1,000, 24.2% of all. Median rank of the true wallet among 1,000: 5 (chance 500). The preregistered bar for "the fingerprint identifies wallets" was a lower interval bound of at least 10 times chance in the 1,000-wallet test. The lower bound is 32.1%, which is 321 times chance, so the bar is met.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/blind-dark.png">
  <img alt="Dot chart of top-1 match rate for three fingerprint variants against chance, for 100 and 1,000 candidates" src="docs/figures/blind-light.png" width="100%">
</picture>

What this does and does not show. It shows that a wallet's way of trading is stable enough across two weeks to pick it out of a crowd, and that style adds a lot beyond volume and size (full fingerprint 53.5% against 23.3% for volume and size alone, among 100). It does not show that the same person is behind a wallet, and says nothing about profit. Bots and market makers are the easiest to match, and the eligible set (24,082 of 192,674 wallets seen in window B) leaves out anyone with fewer than 50 fills or 3 active days in either window.

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/architecture-dark.png">
  <img alt="Seven steps: fill files, daily tables, fingerprint, blind match, archetypes, labels, pairs" src="docs/figures/architecture-light.png" width="100%">
</picture>

The fingerprint has 79 features in 9 groups (volume, size, hours, coins, bias, payoff, hold, slicing, risk). Leverage is not in fill data, so the risk group is a stand-in (largest fill over mean fill, any liquidation) and is labelled that way. Each group counts about equally. Full list and definitions: [PREREGISTRATION.md](PREREGISTRATION.md#fingerprint).

## Archetype atlas

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/atlas-dark.png">
  <img alt="Scatter of 5,000 wallet fingerprints on two principal axes with eight archetypes named by hand" src="docs/figures/atlas-light.png" width="100%">
</picture>

K-means with k = 8 (fixed before looking) on window A. The groups overlap a lot on the first two axes, which together hold only 24% of the variance. 67% of wallets land in the same archetype when their window B fingerprint is assigned. The names are descriptions of the cluster averages, written after seeing them (see [AFTER_SCORING.md](AFTER_SCORING.md)); the rule names set before are kept in `results/profile.json`. Most of the market-maker and whale types do not form their own cluster at this k.

| Archetype | Wallets | Median fills/day | Median fill | Long share | Closed under 1 h | Maker fills | Outside BTC and ETH |
| --- | --- | --- | --- | --- | --- | --- | --- |
| balanced swing | 4,889 | 12 | $28 | 53% | 10% | 0% | 91% |
| intraday | 4,667 | 11 | $295 | 62% | 32% | 0% | 66% |
| majors-heavy intraday | 4,137 | 12 | $179 | 65% | 27% | 0% | 49% |
| swing | 3,200 | 9 | $266 | 83% | 14% | 22% | 78% |
| active passive balanced swing | 3,063 | 68 | $46 | 46% | 0% | 83% | 92% |
| active intraday | 2,776 | 69 | $551 | 73% | 22% | 9% | 62% |
| balanced scalper | 712 | 26 | $94 | 58% | 100% | 36% | 100% |
| active swing | 638 | 141 | $51 | 79% | 2% | 1% | 79% |

Medians over the wallets in each cluster, window A.

## Does the archetype say anything about later profit?

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/outcomes-dark.png">
  <img alt="Share of wallets with net profit in window B for each archetype, with the all-wallet share as a dashed line" src="docs/figures/outcomes-light.png" width="100%">
</picture>

| Archetype (from window A) | Wallets | Profitable in window B | Gap to all wallets, points | Median edge, bps of volume |
| --- | --- | --- | --- | --- |
| balanced scalper | 712 | 48.2% (44.5% to 51.8%) | +20.4 | -0.6 |
| active passive balanced swing | 3,063 | 36.8% (35.1% to 38.6%) | +9.1 | -12.9 |
| balanced swing | 4,889 | 32.6% (31.3% to 34.0%) | +4.9 | -12.5 |
| swing | 3,200 | 32.4% (30.8% to 34.0%) | +4.6 | -22.0 |
| active swing | 638 | 31.0% (27.6% to 34.7%) | +3.3 | -25.5 |
| active intraday | 2,776 | 25.1% (23.5% to 26.7%) | -2.7 | -23.8 |
| intraday | 4,667 | 24.7% (23.4% to 25.9%) | -3.1 | -13.4 |
| majors-heavy intraday | 4,137 | 13.0% (12.0% to 14.0%) | -14.8 | -21.0 |

Overall 27.8% of wallets were net profitable in window B (closed PnL minus fees, no funding). The largest archetype gap is 20.4 points; a random reshuffle of labels gives a 95th percentile of 3.7 points, permutation p = 0.0005. By the preregistered rule (p below 0.01 and gap of at least 3 points) the archetype does carry information about which wallets are profitable in the next two weeks. Read it carefully: the median wallet in every archetype still lost money after fees in window B, the rank correlation of window A and window B edge is only 0.18, and this is two windows from one month. It describes who tended to be net positive. It is not a rule for choosing wallets to copy.

## LOST CHARM and ONE-HIT WONDER

Every wallet that traded in the 30 days (257,982) is checked.

| Label | Rule | Wallets |
| --- | --- | --- |
| LOST CHARM | net PnL of at least +$1,000 in window A, at most -$250 in window B, 50 or more fills in each | 1,860 (1,641 among the eligible set) |
| ONE-HIT WONDER | net PnL over 30 days of at least +$1,000, and the best two orders or the best UTC day make up 60% or more of it | 5,325 (4,284 by two orders, 4,645 by one day, 1,465 among the eligible set) |
| both | | 365 |

Only 7,328 wallets cleared +$1,000 net over the 30 days, and 73% of them are flagged ONE-HIT WONDER, so a big profit here usually meant one big day or two big orders. Regression to the mean explains part of LOST CHARM but not all: of the 3,569 wallets that made $1,000 or more in window A, 55% were net negative in window B, against 72% of all wallets with 50 or more fills in B. Early winners kept doing better than the field, but over half still lost.

Examples with short addresses and amounts are in [results/examples_lost_charm.csv](results/examples_lost_charm.csv) and [results/examples_one_hit_wonder.csv](results/examples_one_hit_wonder.csv). Labels describe the past and are not predictions.

The sibling repo [skill-half-life](https://github.com/PrafullJ0shi/skill-half-life) uses its own locked rule text for the same two labels (GOOD in an early window with at least $250 net and 20 closing fills, then net negative later; one-hit means removing the best one or two closing orders or the best day leaves net PnL at or below zero). The two rules differ on purpose and the counts are not comparable. This repo's rule was locked first.

## Same-operator pairs

A pair is flagged only if each wallet is the other's nearest neighbour in window A and again in window B, their hourly fill counts have cosine similarity of at least 0.8 over the 30 days, and their top-5 coins overlap by at least half. Mutual nearest neighbours: 3,380 pairs in window A, 3,488 in window B, 442 in both. Flagged: **218 pairs** (436 wallets), in [results/same_owner_pairs.csv](results/same_owner_pairs.csv). There is no ground truth, so no hit rate is claimed, and market makers that run many bots are flagged too.

As an anecdote, two wallets that Herd's watcher saw moving together (0xaa7a…af37 and 0xaf9f…a4fa) are not flagged. Their hourly cosine is 0.74 and one is the 16th nearest fingerprint of the other, so the rule is strict and misses real coordination.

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

Measured on the author's box (8 cores, 4 threads used): about 183 million fills, extract 3 min 20 s, build 7 s, blind test 15 s, profile 35 s.

## Files

- [DESIGN.md](DESIGN.md): look and type rules, written first.
- [PREREGISTRATION.md](PREREGISTRATION.md), [AFTER_SCORING.md](AFTER_SCORING.md), [locks/SHA256SUMS](locks/SHA256SUMS).
- `src/fingerprint/`: extractor, features, matcher, archetypes, labels, owners.
- `scripts/`: scoring, profile, figures, README builder, and the script that writes the handwritten notes with [Ductus](https://github.com/PrafullJ0shi/ductus). Only the rendered notes (`docs/hand/`) are committed.
- `results/`: JSON and CSV outputs, short addresses only.

Licence: MIT.
