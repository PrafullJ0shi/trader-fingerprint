"""Blind identity matching: rank the true window-A wallet for each window-B query."""
import random
import numpy as np


def draw_pools(addrs, size, n_pools, seed):
    """Disjoint pools drawn from the sorted address list."""
    rng = random.Random(seed)
    pool = sorted(addrs)
    rng.shuffle(pool)
    return [sorted(pool[i * size:(i + 1) * size]) for i in range(n_pools)]


def ranks(za: np.ndarray, zb: np.ndarray, rng_seed=0):
    """za[i] is the window-A fingerprint of wallet i, zb[i] the window-B one.

    Queries are shuffled so row order carries nothing. Returns, per query, the rank (1 is
    nearest) of its true window-A twin among all candidates. Ties count against the match.
    """
    n = len(za)
    order = np.random.default_rng(rng_seed).permutation(n)
    q = zb[order]
    za = za.astype(np.float64)
    na = (za**2).sum(1)[None, :]
    out = np.empty(n, dtype=np.int64)
    step = 500
    for s in range(0, n, step):
        qq = q[s:s + step]
        d = (qq**2).sum(1)[:, None] + na - 2 * qq @ za.T
        idx = np.arange(s, s + len(qq))
        d_true = d[np.arange(len(qq)), order[idx]]
        # ties count against the match: every other equal candidate is ranked ahead
        out[idx] = (d < d_true[:, None]).sum(1) + (d == d_true[:, None]).sum(1)
    return out


def summarise(rank_lists, n):
    """rank_lists: list of rank arrays, one per pool."""
    allr = np.concatenate(rank_lists)
    if len(rank_lists) == 1:
        rank_lists = [allr[i::200] for i in range(200)]
    top1 = np.array([(r == 1).mean() for r in rank_lists])
    top5 = np.array([(r <= 5).mean() for r in rank_lists])
    rng = np.random.default_rng(3)

    def ci(x):
        b = [x[rng.integers(0, len(x), len(x))].mean() for _ in range(2000)]
        return float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))

    return {
        "pool_size": n, "pools": len(rank_lists), "queries": int(len(allr)),
        "top1": float(top1.mean()), "top1_ci95": ci(top1), "top1_chance": 1.0 / n,
        "top5": float(top5.mean()), "top5_ci95": ci(top5), "top5_chance": min(5.0 / n, 1.0),
        "median_rank": float(np.median(allr)), "median_rank_chance": (n + 1) / 2,
    }
