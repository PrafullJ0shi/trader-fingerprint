import numpy as np
import pandas as pd
from sklearn.cluster import KMeans

from .labels import name_archetype, name_v2

K = 8


def fit(z_a: pd.DataFrame, raw_a: pd.DataFrame, seed=7):
    km = KMeans(n_clusters=K, n_init=20, random_state=seed).fit(z_a.to_numpy())
    lab = pd.Series(km.labels_, index=z_a.index)
    names, v2 = {}, {}
    # name from the raw-unit mean of each cluster's members
    for k in range(K):
        members = raw_a.loc[lab[lab == k].index]
        c = members.mean(numeric_only=True).to_dict()
        base = name_archetype(c)
        names[k] = base
        v2[k] = name_v2(c)
    return km, _number(names, lab), _number(v2, lab)


def _number(names, lab):
    count = pd.Series(names).value_counts()
    out, idx = {}, {}
    for k in sorted(names, key=lambda k: -(lab == k).sum()):
        b = names[k]
        if count[b] > 1:
            idx[b] = idx.get(b, 0) + 1
            out[k] = f"{b} {idx[b]}"
        else:
            out[k] = b
    return out


def assign(km, z: pd.DataFrame, names):
    k = km.predict(z.to_numpy())
    return pd.Series([names[i] for i in k], index=z.index)
