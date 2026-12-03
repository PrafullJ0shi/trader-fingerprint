"""Score the locked pools. Refuses to run if a locked file changed since locks/SHA256SUMS."""
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fingerprint.features import Scaler  # noqa: E402
from fingerprint.match import ranks, summarise  # noqa: E402

VARIANTS = {
    "full": None,
    "activity_only": {"vol", "size"},
    "hours_only": {"hour"},
}


def check_lock():
    bad = []
    for line in (ROOT / "locks" / "SHA256SUMS").read_text().splitlines():
        h, name = line.split("  ", 1)
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != h:
            bad.append(name)
    if bad:
        sys.exit(f"locked files changed after the lock: {bad}")
    print("lock ok")


def main():
    check_lock()
    t0 = time.time()
    raw_a = pd.read_parquet(ROOT / "work" / "raw_a.parquet")
    raw_b = pd.read_parquet(ROOT / "work" / "raw_b.parquet")
    sc = Scaler.fit(raw_a)
    pools = json.loads((ROOT / "work" / "pools.json").read_text())
    out = {"variants": {}}
    for vname, groups in VARIANTS.items():
        za, zb = sc.transform(raw_a, groups), sc.transform(raw_b, groups)
        res = {}
        for key, n in (("pools_100", 100), ("pools_1000", 1000)):
            rl = []
            for i, pool in enumerate(pools[key]):
                rl.append(ranks(za.loc[pool].to_numpy(), zb.loc[pool].to_numpy(), rng_seed=i))
            res[str(n)] = summarise(rl, n)
        # secondary: everyone in one pool
        r = ranks(za.to_numpy(), zb.to_numpy(), rng_seed=99)
        res["all"] = summarise([r], len(za))
        out["variants"][vname] = res
        print(vname, {k: (round(v["top1"], 4), round(v["top5"], 4)) for k, v in res.items()})
    out["seconds"] = round(time.time() - t0, 1)
    (ROOT / "results" / "blind_test.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
