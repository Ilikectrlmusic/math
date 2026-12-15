"""Regenerate the theory and experimental panels from the saved tables."""

import matplotlib as mpl

mpl.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter
import pandas as pd
import numpy as np
from fractions import Fraction as F
from bounds import base, tree_ratio, ratio

mpl.rcParams.update(
    {
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#9aa8b5",
        "axes.labelcolor": "#26374a",
        "text.color": "#142d46",
        "xtick.color": "#3d5366",
        "ytick.color": "#3d5366",
        "axes.titleweight": "bold",
        "pdf.fonttype": 42,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.12,
        "axes.titlepad": 14,
    }
)
teal = "#00796e"
navy = "#184f89"
brick = "#b34028"
gold = "#bd7212"


def frame(ax):
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#dce5eb", lw=0.65)


def save(fig, name):
    fig.savefig("figures/" + name + ".pdf", metadata={"CreationDate": None})
    fig.savefig("figures/" + name + ".png", dpi=280)
    plt.close(fig)


def theory():
    fig, (a, b) = plt.subplots(
        1, 2, figsize=(10.7, 3.85), layout="constrained", gridspec_kw={"wspace": 0.09}
    )
    K = np.arange(2, 17)
    rows = []
    for L, color in ((F(5), navy), (F(4), teal), (F(7, 2), gold)):
        q = 1 / L
        H = ratio(q, base(q))
        vals = []
        for k in K:
            h = tree_ratio(q, int(k))
            vals.append(float(h - H))
            rows.append([str(L), k, str(H), str(h), str(h - H)])
        a.semilogy(K, vals, "o-", color=color, ms=4, lw=1.65, label=f"$L={float(L):g}$")
    pd.DataFrame(rows, columns=["L", "diameter", "silent", "tree", "excess"]).to_csv(
        "results/laws.csv", index=False
    )
    a.set(
        xlabel="Tree diameter in edges",
        ylabel="Absolute gain over silence",
        xticks=range(2, 17, 2),
    )
    a.set_title("A    Worst case over all initial slopes", loc="left")
    a.legend(frameon=False)
    frame(a)
    tab = pd.read_csv("results/separation.csv").query("L==5 and n<=20")
    n = tab.n.to_numpy()
    for name, color, lim in [("root", brick, 2 / 7), ("free", navy, 4 / 15)]:
        lo = tab[name + "_lower"].map(lambda s: float(F(s))).to_numpy()
        hi = tab[name + "_upper"].map(lambda s: float(F(s))).to_numpy()
        b.fill_between(n, lo, hi, color=color, alpha=0.18)
        b.plot(n, hi, ".-", color=color, ms=5, lw=1.5)
        b.plot(n, lo, color=color, lw=1.25)
        b.axhline(lim, ls=":", lw=0.9, color=color)
    b.text(12, 0.291, "Connected     2/7", color=brick, weight="bold")
    b.text(12, 0.272, "Unrestricted     4/15", color=navy, weight="bold")
    b.set(
        xlabel="Path vertices",
        ylabel="Terminal edge tolerance",
        xticks=[5, 8, 11, 14, 17, 20],
        ylim=(0.259, 0.34),
    )
    b.set_title("B    Fixed endpoint profile, $L=5$", loc="left")
    frame(b)
    save(fig, "tree_laws")


def validation():
    f, x = plt.subplots(
        1, 2, figsize=(10.8, 3.8), layout="constrained", gridspec_kw={"wspace": 0.1}
    )
    a, b = x
    v = pd.read_csv("results/validation_tests.csv")
    names = ["4-node path", "7-node tree", "5-node path", "8-node tree", "6-node path"]
    labs = [f"{s}    $L={l}$" for s, l in zip(names, v.L)]
    y = np.arange(5)
    a.axvline(0, color="#63798d", ls=":")
    a.errorbar(
        v.change,
        y,
        xerr=[v.change - v.lo99, v.hi99 - v.change],
        fmt="o",
        color=teal,
        capsize=4,
        lw=2,
    )
    a.set_yticks(y, labs)
    a.set(xlabel="Change in peak / tolerance", xlim=(-0.37, 0.02), ylim=(4.6, -0.6))
    a.set_title("A    Paired differences on fresh draws", loc="left")
    a.set_xticks([-0.3, -0.2, -0.1, 0])
    frame(a)
    stress = pd.read_csv("results/stress.csv").set_index("job")
    j = np.arange(6)
    for ids, direction, color, name in [
        ([71, 72, 73, 74, 77, 78], -1, navy, "Tree rule"),
        ([95, 96, 97, 98, 99, 100], 1, teal, "Interval rule"),
    ]:
        num = [int(stress.loc[f"j{i:03d}", "failures"]) for i in ids]
        bars = b.barh(j + direction * 0.18, num, height=0.35, label=name, color=color)
        b.bar_label(bars, padding=3, fontsize=8)
    b.set_yticks(
        j,
        [
            "12 fractional bits",
            "8 fractional bits",
            r"$\nu=10^{-15}$",
            r"$\nu=10^{-13}$",
            "Retuned, $10^{-15}$",
            "Retuned, $10^{-13}$",
        ],
    )
    b.set(xlabel="Violations among 82 trajectories", xlim=(0, 25), ylim=(5.6, -0.6))
    b.set_title("B    Sensitivity at fixed diameter 3", loc="left")
    b.legend(frameon=False, loc="lower right")
    save(f, "tests")


if __name__ == "__main__":
    theory()
    validation()
