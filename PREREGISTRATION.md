# Preregistration

Written and committed on 4 December 2026 (IST), before any fingerprint was built and before any match was scored. The per-wallet daily totals were being extracted from the fill files at the time of writing, but no feature, label or distance had been computed. The run is judged against this file. Anything not listed here is untested.

## Questions

1. Does a wallet's trading style, measured in one period, identify the same wallet in a later period, among 100 and among 1,000 candidates with identities hidden?
2. Do style archetypes found in the first period say anything useful about the second period, such as which wallets are still profitable?
3. How many wallets were profitable early and are now losing (LOST CHARM), and how many made their profit in one or two trades or one day (ONE-HIT WONDER)?
4. Which pairs of wallets look like one owner?

## Data

Daily Hyperliquid perp fill files kept by Herd of Top Traders, 19 October to 17 November 2026 (UTC), every wallet that traded, read-only. The files are not in this repo. The small per-wallet tables made from them are rebuilt by `fingerprint extract`.

- **Window A:** 19 October to 2 November 2026 (15 days, UTC).
- **Window B:** 3 November to 17 November 2026 (15 days, UTC).
- **Eligible wallet:** at least 50 fills and at least 3 active days in window A, and the same in window B. Nothing else is used to drop a wallet. No wallet is chosen by how it did.

## Fingerprint

Built from one window only. All features come from fills. Leverage is not in fill data, so it is not measured; the risk group below is a stand-in and is labelled as one.

| Group | Features |
| --- | --- |
| volume | log10 of fills per day, share of days active |
| size | mean and standard deviation of log fill notional, share of fills in 5 notional bins (under 100, 100 to 1k, 1k to 10k, 10k to 100k, 100k and over, USD) |
| hours | share of fills in each of the 24 UTC hours |
| coins | share of notional in each of the 30 coins with most notional among eligible wallets in window A, plus other; log number of coins; top-coin share |
| bias | long share of opened notional, maker share of fills |
| payoff | win rate of closing fills with non-zero PnL, log of average win over average loss |
| hold | share of position episodes closed in under 1 minute, in 1 minute to 1 hour, in over 1 hour (all closed the same UTC day), share not closed the same day, mean log hold seconds of the closed ones |
| slicing | log fills per order, share of fills from TWAP orders |
| risk (stand-in for leverage) | log of largest fill over mean fill, any liquidation fill (0 or 1) |

Each feature is clipped to its 1st and 99th percentile and standardised with the mean and standard deviation of the eligible wallets in window A. Window B is standardised with the same numbers. Each group block is then divided by the square root of its number of features, so every group counts about equally.

A position episode starts at a fill with start position 0 and is closed by the first fill that brings the position to 0. Episodes that open before the UTC day or stay open past it are not paired across days, which is why the hold group has a "not closed the same day" share.

## Blind test of identity

1. Pools of wallets are drawn from the sorted list of eligible wallets with `random.Random(20261204)`: 50 disjoint pools of 100 and 10 disjoint pools of 1,000 (drawn separately, so the two sets can overlap each other but not themselves). The pool file is written and its SHA-256 is committed before any scoring. The file itself is not published, because it lists full wallet addresses and this repo shows short addresses only. It is rebuilt exactly by `fingerprint build` (sorted eligible list plus the seed), and the committed hash checks the rebuild.
2. For each pool, the candidates are the window-A fingerprints. Each wallet's window-B fingerprint is the query, with the address removed and the order shuffled. The distance is Euclidean on the standardised, group-scaled vectors. Rank 1 is the nearest.
3. Reported: share of queries whose true wallet ranks first and in the top 5, against chance (1/N and 5/N), with a 95% bootstrap interval over pools. Median rank.
4. Controls: the same test with an activity-only fingerprint (the volume group and the size group), and with the hours group alone. If the full fingerprint does not beat the activity-only one, the report says style adds nothing beyond how big and busy a wallet is.
5. Secondary: one run with all eligible wallets as a single pool.
6. The matching code (`features.py`, `match.py`, `scripts/blind_test.py`), `work/pools.json` and this file are hashed into `locks/SHA256SUMS`, committed and pushed before scoring. The commit time is the timestamp.

"The fingerprint identifies wallets" is claimed only if the top-1 rate in the 1,000-wallet test has a lower interval bound at least 10 times chance. Otherwise the report says it does not.

## Archetypes

K-means with k = 8, seed 7, 20 starts, on window-A fingerprints of all eligible wallets (the group-scaled vectors). Each cluster gets a readable name from its raw-unit centroid, with the first matching rule winning:

1. **bot-like:** hour-of-day entropy at least 0.95 of its maximum and at least 500 fills per day.
2. **scalper:** share of episodes closed under 1 minute plus 1 minute to 1 hour at least 0.6, and at least 50 fills per day.
3. **whale:** mean log fill notional at least ln(10,000).
4. **hedger:** long share of opened notional between 0.4 and 0.6 and number of coins at least 3.
5. **swing trader:** share of episodes not closed the same day at least 0.5.
6. **degen:** share of notional outside BTC and ETH at least 0.7.
7. **casual mixed:** anything else.

If two clusters get one name they are numbered. The rules were written before any centroid was seen.

**Usefulness test.** Archetype comes from window A. The outcomes are, in window B: net PnL positive (closed PnL minus fees, no funding), and net PnL in basis points of traded notional. For each archetype: share of wallets profitable in B with a 95% Wilson interval, against the all-wallet share. A permutation test shuffles archetype labels 2,000 times (seed 11) and records the largest absolute gap between an archetype's share and the overall share; the observed largest gap is compared with that. Also the Spearman correlation of window-A and window-B net PnL in basis points, overall and within each archetype. "Archetype predicts later profit" is claimed only if the permutation p is below 0.01 and the largest gap is at least 3 percentage points. Otherwise the report says it does not.

## Status labels (transparent rules)

These sit beside the labels in the sibling repo `skill-half-life`. If that repo has a different rule text when this one ships, both texts are noted in the README and the numbers here use the rule below.

- **Net PnL** of a wallet in a period: sum of closed PnL minus sum of fees in that period.
- **LOST CHARM:** net PnL in window A of at least +1,000 USD and net PnL in window B of at most -250 USD, with at least 50 fills in each.
- **ONE-HIT WONDER:** net PnL over the 30 days of at least +1,000 USD, and either the two best orders add up to at least 60% of that net PnL, or the best single UTC day is at least 60% of it. An order is all fills sharing an order id on one day.
- A wallet can carry both labels. Labels are descriptions of the past. They are not predictions and not advice.
- Context only: the share of wallets with window-A net PnL of at least +1,000 USD that are net-negative in window B, next to the share that a random reshuffle of window-B PnL among eligible wallets would give. This shows how much of "lost charm" is just regression to the mean.

## Same-owner pairs

A pair is flagged "likely same operator" only if all hold: each wallet is the other's nearest neighbour (mutual rank 1) among eligible wallets using window-A fingerprints and also using window-B fingerprints; the cosine similarity of their hourly fill counts over the 30 days is at least 0.8; and the Jaccard overlap of their top-5 coins is at least 0.5. There is no ground truth, so no hit rate is claimed. The report lists the count and shows a spot check of two wallet pairs that Herd's watcher believes move together, as an anecdote. Market-making firms running several bots will also be flagged, which is expected.

## Not tested

Leverage, funding, account equity, wallets with fewer than 50 fills in a window, any window other than the two above, any use of archetype or labels to pick wallets to copy, any trading with real money. Nothing here is advice and no edge is claimed.

## Changes after the fact

- 2026-12-04, before any scoring: the pool file is kept out of the repo (full addresses), and only its hash is committed. This text above was edited for that. Any later change is listed here with its date and reason.
- 2026-12-04, before any scoring: the first scoring attempt crashed on a read-only array in `features.py` before computing any rank. The one-line fix (copy the array) is committed and the locks are re-hashed. No result had been seen.
