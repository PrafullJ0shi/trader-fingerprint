"""Likely same-operator pairs, by the rule in PREREGISTRATION.md."""
import numpy as np
import pandas as pd
import duckdb
import glob
from scipy import sparse


def mutual_nn(z: np.ndarray, step=1000):
    n = len(z)
    nn = np.empty(n, dtype=np.int64)
    sq = (z**2).sum(1)
    for s in range(0, n, step):
        d = sq[s:s + step, None] + sq[None, :] - 2 * z[s:s + step] @ z.T
        d[np.arange(len(d)), np.arange(s, s + len(d))] = np.inf
        nn[s:s + step] = d.argmin(1)
    return {(i, int(j)) if i < j else (int(j), i) for i, j in enumerate(nn) if nn[j] == i}


def hourly_cosine(days_dir, addrs_i, addrs_j):
    """Cosine of hourly fill-count series over the whole period for each pair."""
    allw = sorted(set(addrs_i) | set(addrs_j))
    fs = sorted(glob.glob(f"{days_dir}/hourly_2026-*.parquet"))
    con = duckdb.connect()
    con.execute("create table w(address varchar)")
    con.executemany("insert into w values (?)", [(a,) for a in allw])
    df = con.execute(f"select h.address, h.hr, sum(h.n) n from read_parquet({fs!r}) h join w using(address) group by 1,2").df()
    ai = {a: k for k, a in enumerate(allw)}
    hr0 = df["hr"].min()
    m = sparse.csr_matrix((df["n"].astype(float), (df["address"].map(ai), df["hr"] - hr0)))
    norm = np.sqrt(m.multiply(m).sum(1)).A1
    out = []
    for a, b in zip(addrs_i, addrs_j):
        i, j = ai[a], ai[b]
        out.append(float(m[i].multiply(m[j]).sum() / (norm[i] * norm[j])) if norm[i] and norm[j] else 0.0)
    return np.array(out)


def top5_coins(days_dir, addrs):
    fs = sorted(glob.glob(f"{days_dir}/coin_day_2026-*.parquet"))
    con = duckdb.connect()
    con.execute("create table w(address varchar)")
    con.executemany("insert into w values (?)", [(a,) for a in sorted(set(addrs))])
    df = con.execute(f"select c.address, c.coin, sum(c.notional) nt from read_parquet({fs!r}) c join w using(address) group by 1,2").df()
    df = df.sort_values(["address", "nt"], ascending=[True, False]).groupby("address").head(5)
    return df.groupby("address")["coin"].apply(set).to_dict()
