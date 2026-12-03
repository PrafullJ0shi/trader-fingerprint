"""Archetypes, usefulness test, status labels and same-owner pairs. Writes results/*.json and .csv."""
import glob
import json
import sys
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fingerprint import archetypes as ar  # noqa: E402
from fingerprint import labels as lb  # noqa: E402
from fingerprint import owners as ow  # noqa: E402
from fingerprint.features import Scaler, WINDOW_A, WINDOW_B  # noqa: E402

DAYS = ROOT / "work" / "days"
R = ROOT / "results"


def short(a):
    return a[:6] + "…" + a[-4:]


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return float(c - h), float(c + h)


def main():
    t0 = time.time()
    raw_a = pd.read_parquet(ROOT / "work" / "raw_a.parquet")
    raw_b = pd.read_parquet(ROOT / "work" / "raw_b.parquet")
    tot_a = pd.read_parquet(ROOT / "work" / "tot_a.parquet")
    tot_b = pd.read_parquet(ROOT / "work" / "tot_b.parquet")
    sc = Scaler.fit(raw_a)
    za, zb = sc.transform(raw_a), sc.transform(raw_b)
    out = {}

    # ---- archetypes
    km, names_v1, names = ar.fit(za, raw_a)
    arch_a = ar.assign(km, za, names)
    arch_b = ar.assign(km, zb, names)
    rows = []
    for k, nm in sorted(names.items(), key=lambda kv: -(arch_a == kv[1]).sum()):
        m = raw_a.loc[arch_a[arch_a == nm].index]
        rows.append({"archetype": nm, "prereg_rule_name": names_v1[k], "wallets": int((arch_a == nm).sum()),
                     "fills_per_day": float(10 ** m["vol_log_fills_day"].median()),
                     "median_fill_usd": float(np.exp(m["size_mean_logn"].median())),
                     "long_share": float(m["bias_long_share"].median()),
                     "closed_under_1h": float((m["hold_lt1m"] + m["hold_1m_1h"]).median()),
                     "not_closed_same_day": float(m["hold_unclosed"].median()),
                     "non_major_share": float((1 - m.get("coin_BTC", 0) - m.get("coin_ETH", 0)).median()),
                     "hour_entropy": float(m["_hour_entropy"].median()),
                     "maker_share": float(m["bias_maker_share"].median())})
    out["archetypes"] = rows
    out["same_archetype_a_to_b"] = float((arch_a == arch_b).mean())

    # ---- usefulness test
    addrs = list(raw_a.index)
    na, nb = lb.net(tot_a).reindex(addrs), lb.net(tot_b).reindex(addrs)
    bps_a = na / tot_a["notional"].reindex(addrs) * 1e4
    bps_b = nb / tot_b["notional"].reindex(addrs) * 1e4
    prof_b = (nb > 0).astype(float)
    overall = float(prof_b.mean())
    per = []
    for nm in [r["archetype"] for r in rows]:
        idx = arch_a == nm
        k, n = int(prof_b[idx].sum()), int(idx.sum())
        lo, hi = wilson(k, n)
        rho = spearmanr(bps_a[idx], bps_b[idx]).statistic
        per.append({"archetype": nm, "n": n, "profitable_b": k / n, "ci95": [lo, hi],
                    "gap_pp": 100 * (k / n - overall), "median_bps_b": float(bps_b[idx].median()),
                    "spearman_a_b_bps": float(rho)})
    rng = np.random.default_rng(11)
    labs = arch_a.to_numpy()
    uniq = pd.Series(labs).unique()
    pv = prof_b.to_numpy()

    def max_gap(l):
        return max(abs(pv[l == u].mean() - pv.mean()) for u in uniq)
    obs = max_gap(labs)
    perm = np.array([max_gap(rng.permutation(labs)) for _ in range(2000)])
    out["usefulness"] = {
        "overall_profitable_b": overall, "per_archetype": per,
        "largest_gap_pp": 100 * obs, "permutation_p": float((1 + (perm >= obs).sum()) / 2001),
        "permutation_gap_95th_pp": float(100 * np.percentile(perm, 95)),
        "spearman_a_b_bps_all": float(spearmanr(bps_a, bps_b).statistic),
        "spearman_a_b_net_usd_all": float(spearmanr(na, nb).statistic),
    }
    u = out["usefulness"]
    u["claim_predicts_later_profit"] = bool(u["permutation_p"] < 0.01 and u["largest_gap_pp"] >= 3)

    # ---- labels, all wallets that traded
    lc = lb.lost_charm(tot_a, tot_b)
    allw = tot_a.index.union(tot_b.index)
    net30 = (lb.net(tot_a).reindex(allw).fillna(0) + lb.net(tot_b).reindex(allw).fillna(0))
    con = duckdb.connect()
    con.execute("set threads=4; set memory_limit='6GB'")
    wd = sorted(glob.glob(f"{DAYS}/wallet_day_2026-*.parquet"))
    best_day = con.execute(f"select address, max(d) best_day from (select address, day, sum(pnl-fee) d from read_parquet({wd!r}) group by 1,2) group by 1").df().set_index("address")["best_day"]
    od = sorted(glob.glob(f"{DAYS}/orders_2026-*.parquet"))
    top2 = con.execute(f"select address, sum(opnl) t2 from (select address, opnl, row_number() over (partition by address order by opnl desc) r from read_parquet({od!r})) where r<=2 group by 1").df().set_index("address")["t2"]
    oh = lb.one_hit(net30, top2.reindex(allw).fillna(0), best_day.reindex(allw).fillna(0))
    elig = set(addrs)
    prof = net30 >= lb.OHW_MIN_NET
    lcs = lc[lc]
    both = set(lcs.index) & set(oh.index[oh["one_hit"]])
    # context: regression to the mean among wallets that earned >= 1000 in A
    early = (lb.net(tot_a) >= lb.LC_EARLY_MIN) & (tot_a["n"] >= lb.LC_MIN_FILLS)
    idx = early[early].index.intersection(tot_b.index[tot_b["n"] >= lb.LC_MIN_FILLS])
    b_neg = (lb.net(tot_b).reindex(idx) < 0).mean()
    pool_b = lb.net(tot_b)[tot_b["n"] >= lb.LC_MIN_FILLS]
    shuffled = float((pool_b < 0).mean())
    out["labels"] = {
        "wallets_seen_30d": int(len(allw)),
        "profitable_30d_net_ge_1000": int(prof.sum()),
        "lost_charm": int(lc.sum()),
        "lost_charm_among_eligible": int(len(elig & set(lcs.index))),
        "one_hit_wonder": int(oh["one_hit"].sum()),
        "one_hit_by_two_orders": int(oh["by_orders"].sum()),
        "one_hit_by_one_day": int(oh["by_day"].sum()),
        "one_hit_among_eligible": int(len(elig & set(oh.index[oh["one_hit"]]))),
        "both_labels": len(both),
        "context_early_winners": int(len(idx)),
        "context_share_early_winners_negative_in_b": float(b_neg),
        "context_share_all_wallets_negative_in_b_same_min_fills": shuffled,
        "rule_lost_charm": f"net A >= {lb.LC_EARLY_MIN:.0f} USD and net B <= {lb.LC_LATE_MAX:.0f} USD, >= {lb.LC_MIN_FILLS} fills in each",
        "rule_one_hit": f"net 30d >= {lb.OHW_MIN_NET:.0f} USD and (best 2 orders or best day) >= {int(lb.OHW_SHARE*100)}% of it",
    }
    # share of profitable wallets that are one-hit
    out["labels"]["one_hit_share_of_profitable"] = float(oh["one_hit"].sum() / max(prof.sum(), 1))
    # cross tab with archetypes (eligible only)
    ct = pd.DataFrame({"arch": arch_a, "lc": lc.reindex(addrs).fillna(False), "oh": oh["one_hit"].reindex(addrs).fillna(False)})
    out["labels_by_archetype"] = {nm: {"n": int((ct.arch == nm).sum()), "lost_charm": int(ct[ct.arch == nm].lc.sum()), "one_hit": int(ct[ct.arch == nm].oh.sum())} for nm in ct.arch.unique()}

    # example tables with short addresses
    na_all, nb_all = lb.net(tot_a), lb.net(tot_b)
    ex_lc = pd.DataFrame({"wallet": [short(a) for a in lcs.index], "net_a_usd": na_all.reindex(lcs.index).round(0).to_numpy(), "net_b_usd": nb_all.reindex(lcs.index).round(0).to_numpy()}).sort_values("net_b_usd").head(25)
    ohi = oh.index[oh["one_hit"]]
    ex_oh = pd.DataFrame({"wallet": [short(a) for a in ohi], "net_30d_usd": net30.reindex(ohi).round(0).to_numpy(), "best_two_orders_usd": top2.reindex(ohi).round(0).to_numpy(), "best_day_usd": best_day.reindex(ohi).round(0).to_numpy()}).sort_values("net_30d_usd", ascending=False).head(25)
    ex_lc.to_csv(R / "examples_lost_charm.csv", index=False)
    ex_oh.to_csv(R / "examples_one_hit_wonder.csv", index=False)
    pd.DataFrame({"wallet": [short(a) for a in addrs], "archetype": arch_a.to_numpy()}).to_csv(R / "wallet_archetypes.csv", index=False)

    # ---- same-owner pairs
    pa, pb = ow.mutual_nn(za.to_numpy()), ow.mutual_nn(zb.to_numpy())
    cand = sorted(pa & pb)
    ai = [addrs[i] for i, _ in cand]
    aj = [addrs[j] for _, j in cand]
    cos = ow.hourly_cosine(DAYS, ai, aj) if cand else np.array([])
    tc = ow.top5_coins(DAYS, ai + aj)
    jac = np.array([len(tc[a] & tc[b]) / max(len(tc[a] | tc[b]), 1) for a, b in zip(ai, aj)])
    keep = (cos >= 0.8) & (jac >= 0.5)
    pairs = pd.DataFrame({"wallet_1": [short(a) for a in ai], "wallet_2": [short(a) for a in aj], "hourly_cosine": cos.round(3), "top5_coin_jaccard": jac.round(2)})[keep]
    pairs.to_csv(R / "same_owner_pairs.csv", index=False)
    out["owners"] = {"mutual_nn_pairs_a": len(pa), "mutual_nn_pairs_b": len(pb), "mutual_in_both": len(cand),
                     "flagged_pairs": int(keep.sum()),
                     "wallets_in_flagged_pairs": int(len(set(np.array(ai)[keep]) | set(np.array(aj)[keep])))}
    # anecdote: two wallets the watcher believes move together (0xaa7a...af37, 0xaf9f...a4fa)
    def find(pre, suf):
        m = [a for a in allw if a.startswith(pre) and a.endswith(suf)]
        return m[0] if m else None
    x, y = find("0xaa7a", "af37"), find("0xaf9f", "a4fa")
    an = {"found": bool(x and y)}
    if x and y:
        an["eligible"] = bool(x in elig and y in elig)
        an["hourly_cosine"] = float(ow.hourly_cosine(DAYS, [x], [y])[0])
        if an["eligible"]:
            ia, ib = addrs.index(x), addrs.index(y)
            an["fingerprint_distance_a"] = float(np.linalg.norm(za.iloc[ia] - za.iloc[ib]))
            dist = np.linalg.norm(za.to_numpy() - za.iloc[ia].to_numpy(), axis=1)
            an["rank_of_other_wallet_by_distance_a"] = int((dist < dist[ib]).sum())
    out["owners"]["anecdote_pair"] = an
    out["seconds"] = round(time.time() - t0, 1)
    (R / "profile.json").write_text(json.dumps(out, indent=1))
    # atlas data for the figure
    pca = __import__("sklearn.decomposition", fromlist=["PCA"]).PCA(2, random_state=7).fit(za.to_numpy())
    xy = pca.transform(za.to_numpy())
    out["pca_explained"] = pca.explained_variance_ratio_.tolist()
    (R / "profile.json").write_text(json.dumps(out, indent=1))
    pd.DataFrame({"x": xy[:, 0], "y": xy[:, 1], "archetype": arch_a.to_numpy()}).to_parquet(ROOT / "work" / "atlas.parquet")
    out_ev = pca.explained_variance_ratio_.tolist()
    print(json.dumps({k: out[k] for k in ("labels", "owners")}, indent=1))
    print(pd.DataFrame(rows).round(2).to_string())
    print(json.dumps(out["usefulness"], indent=1)[:2500]); print("pca", out_ev)


if __name__ == "__main__":
    main()
