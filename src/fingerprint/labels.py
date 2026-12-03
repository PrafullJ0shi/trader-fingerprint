"""Status labels and the archetype naming rules, exactly as written in PREREGISTRATION.md."""
import numpy as np
import pandas as pd

LC_EARLY_MIN = 1000.0
LC_LATE_MAX = -250.0
LC_MIN_FILLS = 50
OHW_MIN_NET = 1000.0
OHW_SHARE = 0.60


def net(tot: pd.DataFrame) -> pd.Series:
    return tot["pnl"] - tot["fee"]


def lost_charm(tot_a: pd.DataFrame, tot_b: pd.DataFrame) -> pd.Series:
    idx = tot_a.index.intersection(tot_b.index)
    a, b = tot_a.loc[idx], tot_b.loc[idx]
    ok = (net(a) >= LC_EARLY_MIN) & (net(b) <= LC_LATE_MAX) & (a["n"] >= LC_MIN_FILLS) & (b["n"] >= LC_MIN_FILLS)
    return ok


def one_hit(total_net: pd.Series, top2_orders: pd.Series, best_day: pd.Series) -> pd.DataFrame:
    base = total_net >= OHW_MIN_NET
    by_orders = base & (top2_orders >= OHW_SHARE * total_net)
    by_day = base & (best_day >= OHW_SHARE * total_net)
    return pd.DataFrame({"one_hit": by_orders | by_day, "by_orders": by_orders, "by_day": by_day})


def name_archetype(c: dict) -> str:
    """c holds raw-unit centroid values. First matching rule wins."""
    fills_day = 10 ** c["vol_log_fills_day"]
    if c["_hour_entropy"] >= 0.95 and fills_day >= 500:
        return "bot-like"
    if c["hold_lt1m"] + c["hold_1m_1h"] >= 0.6 and fills_day >= 50:
        return "scalper"
    if c["size_mean_logn"] >= np.log(10000):
        return "whale"
    if 0.4 <= c["bias_long_share"] <= 0.6 and np.exp(c["coin_log_n"]) >= 3:
        return "hedger"
    if c["hold_unclosed"] >= 0.5:
        return "swing trader"
    if 1.0 - c.get("coin_BTC", 0) - c.get("coin_ETH", 0) >= 0.7:
        return "degen"
    return "casual mixed"


def name_v2(c: dict) -> str:
    """Descriptive name written AFTER the centroids were seen (see AFTER_SCORING.md).

    Order: active, passive, bias, coin mix, tempo.
    """
    parts = []
    fills_day = 10 ** c["vol_log_fills_day"]
    if fills_day >= 50:
        parts.append("active")
    if c["bias_maker_share"] >= 0.5:
        parts.append("passive")
    if c["bias_long_share"] >= 0.75:
        parts.append("long-biased")
    elif 0.4 <= c["bias_long_share"] <= 0.6:
        parts.append("balanced")
    nm = 1.0 - c.get("coin_BTC", 0) - c.get("coin_ETH", 0)
    if nm >= 0.85:
        parts.append("altcoin")
    elif nm < 0.55:
        parts.append("majors-heavy")
    if c["hold_lt1m"] + c["hold_1m_1h"] >= 0.6:
        parts.append("scalper")
    elif c["hold_unclosed"] >= 0.5:
        parts.append("swing")
    else:
        parts.append("intraday")
    return " ".join(parts)
