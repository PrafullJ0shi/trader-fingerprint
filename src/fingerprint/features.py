"""Raw fingerprint features for one window, plus the standardiser and group scaling.

Groups and features are the ones listed in PREREGISTRATION.md. Nothing here looks at
who did well later.
"""
import glob
import json
from dataclasses import dataclass, field
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

WINDOW_A = ("2026-10-19", "2026-11-02")
WINDOW_B = ("2026-11-03", "2026-11-17")
MIN_FILLS = 50
MIN_DAYS = 3
MAJORS = ("BTC", "ETH")
HOURS = [f"h{h:02d}" for h in range(24)]
SIZE_BINS = ["s_lt100", "s_100_1k", "s_1k_10k", "s_10k_100k", "s_ge100k"]
N_TOP_COINS = 30


def _files(days_dir, name, window):
    lo, hi = window
    out = []
    for p in sorted(glob.glob(f"{days_dir}/{name}_2026-*.parquet")):
        d = Path(p).stem.split("_")[-1]
        if lo <= d <= hi:
            out.append(p)
    return out


def _con():
    con = duckdb.connect()
    con.execute("set threads=4; set memory_limit='6GB'")
    return con


def n_days(window):
    return (pd.Timestamp(window[1]) - pd.Timestamp(window[0])).days + 1


def window_totals(days_dir, window) -> pd.DataFrame:
    """Per-wallet sums over the window from the wallet-day tables."""
    fs = _files(days_dir, "wallet_day", window)
    cols = ["n", "notional", *SIZE_BINS, "sum_logn", "sum_logn2", "open_long_notional", "open_short_notional",
            "n_maker", "n_orders", "n_twap", "pnl", "fee", "n_win", "n_loss", "gross_win", "gross_loss", "n_liq",
            "max_fill_notional", *HOURS]
    sums = ", ".join(f"sum({c}) {c}" for c in cols if c != "max_fill_notional")
    q = (f"select address, count(*) active_days, max(max_fill_notional) max_fill_notional, {sums} "
         f"from read_parquet({fs!r}) group by address")
    df = _con().execute(q).df().set_index("address")
    return df


def window_holds(days_dir, window) -> pd.DataFrame:
    fs = _files(days_dir, "holds", window)
    q = (f"select address, sum(n_ep) n_ep, sum(n_closed) n_closed, sum(sum_log_hold) sum_log_hold, "
         f"sum(hold_lt1m) hold_lt1m, sum(hold_1m_1h) hold_1m_1h, sum(hold_ge1h) hold_ge1h, sum(n_unclosed) n_unclosed "
         f"from read_parquet({fs!r}) group by address")
    return _con().execute(q).df().set_index("address")


def window_coins(days_dir, window) -> pd.DataFrame:
    fs = _files(days_dir, "coin_day", window)
    q = f"select address, coin, sum(notional) notional from read_parquet({fs!r}) group by address, coin"
    return _con().execute(q).df()


def eligible_wallets(totals_a, totals_b):
    ok_a = (totals_a["n"] >= MIN_FILLS) & (totals_a["active_days"] >= MIN_DAYS)
    ok_b = (totals_b["n"] >= MIN_FILLS) & (totals_b["active_days"] >= MIN_DAYS)
    return sorted(set(totals_a.index[ok_a]) & set(totals_b.index[ok_b]))


def top_coins(coins_a: pd.DataFrame, addrs, n=N_TOP_COINS):
    c = coins_a[coins_a["address"].isin(set(addrs))].groupby("coin")["notional"].sum()
    return list(c.sort_values(ascending=False).index[:n])


def raw_features(tot, holds, coins, addrs, window, top) -> pd.DataFrame:
    """One row per wallet, one column per feature, no scaling yet."""
    t = tot.reindex(addrs)
    h = holds.reindex(addrs).fillna(0.0)
    nd = n_days(window)
    f = pd.DataFrame(index=pd.Index(addrs, name="address"))
    f["vol_log_fills_day"] = np.log10(t["n"] / nd)
    f["vol_active_share"] = t["active_days"] / nd
    mean_ln = t["sum_logn"] / t["n"]
    f["size_mean_logn"] = mean_ln
    f["size_std_logn"] = np.sqrt(np.maximum(t["sum_logn2"] / t["n"] - mean_ln**2, 0))
    for b in SIZE_BINS:
        f[f"size_{b}"] = t[b] / t["n"]
    hc = t[HOURS].to_numpy(dtype=float)
    hs = hc / hc.sum(axis=1, keepdims=True)
    for i, c in enumerate(HOURS):
        f[f"hour_{c}"] = hs[:, i]
    cc = coins[coins["address"].isin(set(addrs))].pivot_table(index="address", columns="coin", values="notional", aggfunc="sum").reindex(addrs).fillna(0.0)
    tot_n = cc.sum(axis=1).replace(0, np.nan)
    shares = cc.div(tot_n, axis=0).fillna(0.0)
    for c in top:
        f[f"coin_{c}"] = shares[c] if c in shares else 0.0
    f["coin_other"] = 1.0 - sum(f[f"coin_{c}"] for c in top)
    f["coin_log_n"] = np.log(cc.gt(0).sum(axis=1).clip(lower=1))
    f["coin_top_share"] = shares.max(axis=1)
    f["bias_long_share"] = t["open_long_notional"] / (t["open_long_notional"] + t["open_short_notional"]).replace(0, np.nan)
    f["bias_maker_share"] = t["n_maker"] / t["n"]
    cl = t["n_win"] + t["n_loss"]
    f["payoff_win_rate"] = t["n_win"] / cl.replace(0, np.nan)
    aw = (t["gross_win"] / t["n_win"].replace(0, np.nan))
    al = (t["gross_loss"] / t["n_loss"].replace(0, np.nan))
    f["payoff_log_ratio"] = np.log((aw + 1e-6) / (al + 1e-6))
    ne = h["n_ep"].replace(0, np.nan)
    f["hold_lt1m"] = h["hold_lt1m"] / ne
    f["hold_1m_1h"] = h["hold_1m_1h"] / ne
    f["hold_ge1h"] = h["hold_ge1h"] / ne
    f["hold_unclosed"] = h["n_unclosed"] / ne
    f["hold_mean_log"] = h["sum_log_hold"] / h["n_closed"].replace(0, np.nan)
    f["slice_log_fills_per_order"] = np.log(t["n"] / t["n_orders"].clip(lower=1))
    f["slice_twap_share"] = t["n_twap"] / t["n"]
    mean_fill = t["notional"] / t["n"]
    f["risk_log_max_over_mean"] = np.log((t["max_fill_notional"] + 1e-6) / (mean_fill + 1e-6))
    f["risk_any_liq"] = (t["n_liq"] > 0).astype(float)
    f["_hour_entropy"] = -(np.where(hs > 0, hs * np.log(np.where(hs > 0, hs, 1)), 0)).sum(axis=1) / np.log(24)
    return f


def group_of(col: str) -> str:
    if col.startswith("_"):
        return "_"
    return col.split("_", 1)[0]


GROUP_ORDER = ["vol", "size", "hour", "coin", "bias", "payoff", "hold", "slice", "risk"]


@dataclass
class Scaler:
    cols: list
    lo: np.ndarray = None
    hi: np.ndarray = None
    mu: np.ndarray = None
    sd: np.ndarray = None
    fill: np.ndarray = None
    gscale: np.ndarray = None

    @classmethod
    def fit(cls, raw: pd.DataFrame):
        cols = [c for c in raw.columns if not c.startswith("_")]
        x = raw[cols]
        fill = x.median().to_numpy()
        xv = x.fillna(pd.Series(fill, index=cols))
        lo, hi = xv.quantile(0.01).to_numpy(), xv.quantile(0.99).to_numpy()
        xc = xv.clip(lower=lo, upper=hi, axis=1)
        mu, sd = xc.mean().to_numpy().copy(), xc.std(ddof=0).to_numpy().copy()
        sd[sd < 1e-9] = 1.0
        counts = pd.Series([group_of(c) for c in cols]).value_counts()
        gscale = np.array([1.0 / np.sqrt(counts[group_of(c)]) for c in cols])
        return cls(cols, lo, hi, mu, sd, fill, gscale)

    def transform(self, raw: pd.DataFrame, groups=None) -> pd.DataFrame:
        x = raw[self.cols].fillna(pd.Series(self.fill, index=self.cols))
        x = x.clip(lower=self.lo, upper=self.hi, axis=1)
        z = (x - self.mu) / self.sd * self.gscale
        if groups is not None:
            keep = [c for c in self.cols if group_of(c) in groups]
            z = z[keep]
        return z
