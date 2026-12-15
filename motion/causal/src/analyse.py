"""Paired IID comparisons, excluding designed stress rows. Exploratory, not preregistered."""

import numpy as np, pandas as pd
from scipy.stats import ttest_1samp, t

x = pd.read_csv("results/runs.csv")


def conditions():
    chunk = x.query("tag in ('main','effort','repeat','missing') and N==4 and L==4")
    assert len(chunk) == 6 * 98 * 5
    print(
        chunk.groupby("source").agg(
            cases=("sample", "size"),
            passed=("motion_ok", "sum"),
            worst=("peak", "max"),
            force=("torque", "max"),
            risk=("risk", "max"),
        )
    )
    part = chunk.query("kind=='random'").copy()
    print(
        part.groupby("source").agg(
            cases=("sample", "size"),
            passed=("motion_ok", "sum"),
            mean=("peak", "mean"),
            force=("torque", "mean"),
            risk=("risk", "mean"),
            effort=("work", "mean"),
        )
    )
    part.groupby(["seed", "source"])[
        ["peak", "torque", "work", "risk", "motion_ok"]
    ].mean().reset_index().to_csv("results/by_seed.csv", index=False)
    out = []
    for key in ("torque", "work", "peak", "risk"):
        frame = part.pivot(index=["seed", "sample"], columns="source", values=key)
        assert not frame.isna().any().any()
        for new, old in [
            ("economy", "ordered"),
            ("economy", "local"),
            ("economy", "nearest"),
            ("ordered", "local"),
        ]:
            a = frame[new]
            b = frame[old]
            d = a - b
            n = len(d)
            s = d.std()
            e = t.ppf(0.975, n - 1) * s / np.sqrt(n)
            out.append(
                [
                    key,
                    new,
                    old,
                    n,
                    a.mean(),
                    b.mean(),
                    d.mean(),
                    s,
                    d.mean() - e,
                    d.mean() + e,
                    ttest_1samp(d, 0.0).pvalue,
                    (d < 0).sum(),
                    (d > 0).sum(),
                    (d == 0).sum(),
                ]
            )
    df = pd.DataFrame(
        out,
        columns=[
            "metric",
            "new",
            "reference",
            "n",
            "mean_new",
            "mean_old",
            "diff",
            "sd",
            "lo",
            "hi",
            "p",
            "smaller",
            "larger",
            "tied",
        ],
    )
    idx = df.p.sort_values().index
    df.loc[idx, "holm"] = np.minimum(
        1, np.maximum.accumulate(df.p.loc[idx].to_numpy() * np.arange(len(idx), 0, -1))
    )
    print(
        df.query("new=='economy' and reference in ('ordered','local')").to_string(
            index=False
        )
    )
    df.to_csv("results/paired.csv", index=False)


def aggregates():
    print("total", len(x), "max risk", x.risk.max(), "max abs error", x.error.max())
    print("stress grouped")
    print(
        x.groupby("tag").agg(
            total=("peak", "size"),
            passes=("motion_ok", "sum"),
            max_peak=("peak", "max"),
            max_risk=("risk", "max"),
        )
    )
    print("first-seed all")
    tables = (
        x.query("job<30 or 72<=job<=81")
        .groupby(["N", "L", "job", "source"])
        .agg(
            total=("peak", "size"),
            passed=("motion_ok", "sum"),
            max_peak=("peak", "max"),
            torque=("torque", "max"),
            risk=("risk", "max"),
        )
        .reset_index()
    )
    tables.to_csv("results/core.csv", index=False)
    print(tables.to_string(index=False))
    a = x.query("tag=='main' and source=='ordered'")
    b = x.query("tag=='fine'")
    cols = ["N", "L", "sample"]
    rows = a.merge(b, on=cols, suffixes=("_base", "_fine"))
    out = rows[cols].copy()
    for var in ["motion_ok", "torque", "peak", "error", "risk"]:
        out[var] = abs(
            rows[var + "_base"].astype(float) - rows[var + "_fine"].astype(float)
        )
    print("refinement maximum", out.iloc[:, 3:].max())
    out.to_csv("results/refine.csv", index=False)
    print(
        "initial and refined summary",
        np.array_equal(
            pd.read_csv("logs/base_summary.csv").values,
            pd.read_csv("results/summary.csv").values[:72],
        ),
    )


if __name__ == "__main__":
    conditions()
    aggregates()
