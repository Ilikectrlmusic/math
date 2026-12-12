"""Rebuild publication figures from released tables."""

import numpy as np
import pandas as pd
from pathlib import Path
import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt

mpl.rcParams.update(
    {
        "font.size": 9,
        "axes.spines.right": False,
        "axes.spines.top": False,
        "pdf.fonttype": 42,
        "axes.labelcolor": "#1b3340",
        "axes.titlecolor": "#142F3A",
        "text.color": "#142F3A",
        "axes.edgecolor": "#467075",
        "xtick.color": "#1b3340",
        "ytick.color": "#1b3340",
        "axes.titlesize": 10.4,
        "axes.titleweight": "bold",
    }
)


def finish(fig, name):
    fig.tight_layout(pad=0.45, w_pad=1.2)
    for ext in ["pdf", "png"]:
        fig.savefig(
            f"figures/{name}.{ext}", dpi=360, bbox_inches="tight", pad_inches=0.04
        )
    plt.close(fig)


def prep(ax, title, x, y):
    ax.set_title(title, loc="left", pad=8)
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    ax.grid(True, axis="y", alpha=0.22)


def get(k):
    return pd.read_csv(f"results/{k}.csv")


t = "#147879"
a = "#c14b28"
b = "#3850a0"


def run():
    Path("figures").mkdir(exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.68))
    for ax, name, title, threshold, x0, xt in zip(
        axes,
        ["oracle", "vector"],
        ["A   Four phases", "B   Two constraints"],
        [1 / 6, 1 / 9],
        [96, 3],
        [[128, 512, 2048], [4, 8, 16, 32, 64]],
    ):
        d = get(name)
        d = d[d.B >= x0]
        ax.plot(d.B, d.scaled, "o-", color=t, ms=4)
        ax.axhline(threshold, ls="--", lw=1.3, c=b)
        if name == "oracle":
            ax.axhline(1 / 3, ls=":", lw=1.7, c=a)
            ax.text(300, 0.344, "Pair only  1/3", color=a)
            ax.text(103, 0.174, "Limit  1/6", color=b)
        else:
            ax.text(3.1, 0.115, "Limit  1/9", color=b)
        ax.set_xscale("log", base=2)
        ax.set_xticks(xt, xt)
        prep(ax, title, "Log budget  B", r"$B(1/2-\bar b)$")
    finish(fig, "certificates")
    d = get("positive_bounds")
    fig, (ax, az) = plt.subplots(1, 2, figsize=(6.55, 2.67))
    ax.plot(d.s, d.scaled, "o-", color=t, ms=4, label="Balanced")
    ax.plot(
        d.s,
        d.log2K_upper * (0.5 / (2 * d.s + 1)),
        "d-",
        ms=3.5,
        color=a,
        label="Round up",
    )
    ax.axhline(d.limit[0], ls="--", lw=1.2, c=b, label="Optimal limit")
    ax.set_xscale("log", base=2)
    ax.set_xticks([2, 8, 32, 128, 512, 2048], [2, 8, 32, 128, 512, 2048])
    ax.legend(frameon=False, fontsize=8)
    prep(ax, "A   Worst-case certificate", "Free steps  s", "Scaled excess")
    z = get("paired").query("profile=='iid' and measure=='edit'")
    az.axhline(0, c="#51626a", lw=0.95)
    az.errorbar(
        z.s,
        z.delta * 100,
        yerr=100 * (z.upper - z.delta),
        capsize=3,
        fmt="o",
        c=t,
        ms=4,
    )
    az.set_xscale("log", base=2)
    az.set_xticks(z.s, z.s)
    prep(az, "B   Fair requests", "Free steps  s", "Edit difference (pp)")
    finish(fig, "calendar")
    fig, (ax, az) = plt.subplots(1, 2, figsize=(7.2, 2.8))
    for k, d in pd.concat([get("extra"), get("oracle")]).groupby("k"):
        d = d.query("B>=128 and B<=2048")
        ax.plot(
            d.B,
            d.scaled,
            "o-",
            ms=3.5,
            lw=1.5,
            label=f"{2*k} phases",
            color=[b, t, a, "#9c681a", "#764396"][k - 1],
        )
    ax.set_yscale("log")
    ax.set_xscale("log", base=2)
    ax.set_xticks([128, 256, 512, 1024, 2048], [128, 256, 512, 1024, 2048])
    ax.axhline(1 / 6, ls="--", c="#23364a")
    ax.legend(frameon=False, ncols=2, fontsize=7.5)
    prep(ax, "A   Size sensitivity", "Log budget  B", "Scaled shortfall")
    ax = az
    for level, (u, col) in enumerate([([0, -5, -6, 1, 0], t), ([0, -7, -6, -1, 0], a)]):
        y = np.asarray(u) - min(u)
        x = [0, 1, 1.5, 2.5, 3]
        ax.plot(x, y, "o-", label=f"Resource {level+1}", color=col, ms=4)
    ax.set_xticks([0.5, 1.25, 2, 2.75], ["A", "C", "B", "C"])
    ax.set_yticks([0, 2, 4, 6, 7])
    ax.legend(frameon=False, loc="center", bbox_to_anchor=(0.54, 0.76), fontsize=8)
    prep(
        ax,
        "B   Capacity-filling tour",
        "Phase (duration to scale)",
        "Shifted primitive",
    )
    finish(fig, "sensitivity")
    d = get("game")
    fig, ax = plt.subplots(figsize=(6.9, 2.35))
    for B, field, label, style, col in [
        (2, "worst_edits", "Causal, B = 2", "-", a),
        (2, "lag_edits", "Lag, B = 2", "-", b),
        (3, "worst_edits", "Causal, B = 3", "--", t),
    ]:
        s = d[(d.B == B) & (d.n >= 2)]
        ax.plot(s.n, s[field] / s.n, style, label=label, c=col, lw=1.6)
    ax.set_xscale("log", base=2)
    ax.legend(frameon=False, ncols=3, fontsize=8, loc="center right")
    prep(ax, "A finite-budget separation", "Horizon", "Minimum edit fraction")
    finish(fig, "separation")


if __name__ == "__main__":
    run()
