import numpy as np
from fingerprint.match import ranks, draw_pools, summarise


def test_perfect_match():
    rng = np.random.default_rng(0)
    za = rng.normal(size=(50, 6))
    r = ranks(za, za + 1e-6 * rng.normal(size=za.shape))
    assert (r == 1).all()


def test_random_is_near_chance():
    rng = np.random.default_rng(1)
    za, zb = rng.normal(size=(2000, 6)), rng.normal(size=(2000, 6))
    r = ranks(za, zb)
    assert (r == 1).mean() < 0.01
    assert 700 < np.median(r) < 1300


def test_ties_count_against():
    za = np.zeros((10, 3))
    r = ranks(za, za)
    assert (r == 10).all()


def test_pools_disjoint_and_sorted():
    addrs = [f"0x{i:04d}" for i in range(1000)]
    pools = draw_pools(addrs, 100, 5, 1)
    flat = [a for p in pools for a in p]
    assert len(set(flat)) == 500
    assert all(p == sorted(p) for p in pools)


def test_summarise_chance():
    s = summarise([np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])] * 3, 10)
    assert s["top1_chance"] == 0.1 and s["top5"] == 0.5
