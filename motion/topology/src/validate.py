"""Frozen second sample, random cases only. Corners are generated for indexing,
but are not validation draws and are not run as validation observations."""

from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import ttest_1samp, t
import plant


def run():
    original = plant.worlds

    def fresh(*args):
        label, P, E = original(*args)
        assert (label[-48:] == "random").all()
        return label[-48:], P[-48:], E[:, -48:]

    plant.worlds = fresh
    folder = Path("results/validation")
    folder.mkdir(parents=True, exist_ok=True)
    summary = []
    rows = []
    for k, extra, L in ((3, 0, 4), (3, 3, 4), (4, 0, 4), (4, 3, 4), (5, 0, 5)):
        group = []
        for seed in [931119, 931127, 931153]:
            for source in ("tree", "adaptive"):
                df, tape = plant.run(k, extra, L, seed, source)
                label = f"{k}_{extra}_{L}_{seed}_{source}"
                np.savez_compressed(folder / (label + ".npz"), **tape)
                if source == "tree":
                    first = tape
                else:
                    for key in ["P", "errors", "times"]:
                        assert np.array_equal(first[key], tape[key])
                group.append(
                    df.assign(
                        source=source, k=k, extra=extra, L=L, seed=seed, job=label
                    )
                )
                print(label, len(df), sum(~df.motion_ok), df.peak.max(), flush=True)
        g = pd.concat(group, ignore_index=True)
        rows.append(g)
        peak = g.pivot(index=["seed", "sample"], columns="source", values="peak")
        delta = peak.adaptive - peak.tree
        m = delta.mean()
        sd = delta.std()
        half = t.ppf(0.995, len(delta) - 1) * sd / np.sqrt(len(delta))
        p = ttest_1samp(delta, 0).pvalue
        summary.append(
            [
                k,
                extra,
                L,
                len(delta),
                peak.tree.mean(),
                peak.adaptive.mean(),
                m,
                sd,
                m - half,
                m + half,
                p,
                min(1, 5 * p),
                sum(~g.motion_ok),
                g[g.source == "adaptive"].work.mean()
                - g[g.source == "tree"].work.mean(),
            ]
        )
    pd.concat(rows, ignore_index=True).to_csv(
        "results/validation.csv.gz",
        index=False,
        compression={"method": "gzip", "mtime": 0},
    )
    out = pd.DataFrame(
        summary,
        columns=[
            "k",
            "extra",
            "L",
            "pairs",
            "tree",
            "adaptive",
            "change",
            "sd",
            "lo99",
            "hi99",
            "p",
            "adjusted_p",
            "failures_both",
            "work_change",
        ],
    )
    out.to_csv("results/validation_tests.csv", index=False)
    print(out.to_string(index=False))
    plant.worlds = original


if __name__ == "__main__":
    run()
