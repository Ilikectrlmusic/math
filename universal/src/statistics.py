"""Exploratory paired tests. Holm family comprises all 63 dependent comparisons."""

import numpy as np
import pandas as pd
from scipy.stats import t
from .positive import cfg

d = pd.read_csv("results/paired.csv")
n = cfg["replications"]
d["p_unadjusted"] = 2 * t.sf(np.abs(d.delta / d.sd) * np.sqrt(n), n - 1)
p = d.p_unadjusted.to_numpy()
assert len(p) == 63 and np.isfinite(p).all()
idx = np.argsort(p)
corrected = np.empty_like(p)
corrected[idx] = np.minimum(1, np.maximum.accumulate(p[idx] * np.arange(len(p), 0, -1)))
d["p_holm"] = corrected
d.to_csv("results/multiplicity.csv", index=False)
print(
    d[(d.profile == "iid") & (d.measure == "edit")][
        ["s", "delta", "p_unadjusted", "p_holm"]
    ].to_string(index=False)
)
print("Holm < 0.05:", (d.p_holm < 0.05).sum())
