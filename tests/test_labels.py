import pandas as pd
from fingerprint import labels as lb


def tot(pnl, fee, n=100):
    return pd.DataFrame({"pnl": pnl, "fee": fee, "n": n}, index=["a", "b", "c"])


def test_lost_charm_rule():
    a = tot([2000, 2000, 500], [10, 10, 10])
    b = tot([-500, 100, -900], [10, 10, 10])
    r = lb.lost_charm(a, b)
    assert r["a"] and not r["b"] and not r["c"]


def test_lost_charm_needs_fills():
    a = tot([2000, 0, 0], [0, 0, 0], n=10)
    b = tot([-900, 0, 0], [0, 0, 0], n=10)
    assert not lb.lost_charm(a, b).any()


def test_one_hit():
    net = pd.Series({"x": 5000.0, "y": 5000.0, "z": 500.0})
    top2 = pd.Series({"x": 4000.0, "y": 1000.0, "z": 500.0})
    day = pd.Series({"x": 1000.0, "y": 1000.0, "z": 500.0})
    r = lb.one_hit(net, top2, day)
    assert r.loc["x", "one_hit"] and not r.loc["y", "one_hit"] and not r.loc["z", "one_hit"]


def test_names_are_rule_driven():
    base = dict(vol_log_fills_day=3.0, _hour_entropy=0.97, hold_lt1m=0, hold_1m_1h=0, size_mean_logn=5,
                bias_long_share=0.9, coin_log_n=0, hold_unclosed=0, coin_BTC=1, coin_ETH=0, bias_maker_share=0)
    assert lb.name_archetype(base) == "bot-like"
    assert lb.name_archetype({**base, "vol_log_fills_day": 1.0}) == "casual mixed"
