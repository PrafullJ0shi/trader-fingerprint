"""Build step: raw features for both windows, eligible list, pools. No scoring here."""
import json
import pickle
from pathlib import Path

import pandas as pd

from . import features as F
from .match import draw_pools

SEED = 20261204


def build(days_dir: Path, work: Path, data_dir: Path, results: Path):
    work.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)
    results.mkdir(parents=True, exist_ok=True)
    tot_a, tot_b = F.window_totals(days_dir, F.WINDOW_A), F.window_totals(days_dir, F.WINDOW_B)
    addrs = F.eligible_wallets(tot_a, tot_b)
    hold_a, hold_b = F.window_holds(days_dir, F.WINDOW_A), F.window_holds(days_dir, F.WINDOW_B)
    coins_a, coins_b = F.window_coins(days_dir, F.WINDOW_A), F.window_coins(days_dir, F.WINDOW_B)
    top = F.top_coins(coins_a, addrs)
    raw_a = F.raw_features(tot_a, hold_a, coins_a, addrs, F.WINDOW_A, top)
    raw_b = F.raw_features(tot_b, hold_b, coins_b, addrs, F.WINDOW_B, top)
    raw_a.to_parquet(work / "raw_a.parquet")
    raw_b.to_parquet(work / "raw_b.parquet")
    tot_a.to_parquet(work / "tot_a.parquet")
    tot_b.to_parquet(work / "tot_b.parquet")
    pools100 = draw_pools(addrs, 100, 50, SEED)
    pools1000 = draw_pools(addrs, 1000, 10, SEED + 1)
    (work / "pools.json").write_text(json.dumps({"seed": SEED, "pools_100": pools100, "pools_1000": pools1000}, indent=0))
    summary = {
        "wallets_seen_a": int(len(tot_a)), "wallets_seen_b": int(len(tot_b)), "eligible": len(addrs),
        "top_coins": top, "window_a": F.WINDOW_A, "window_b": F.WINDOW_B,
        "n_features": len([c for c in raw_a.columns if not c.startswith("_")]),
        "pools_100": len(pools100), "pools_1000": len(pools1000),
    }
    (results / "build_summary.json").write_text(json.dumps(summary, indent=1))
    return summary
