"""Draw figures from the certified values and paired trials without a display."""

from pathlib import Path
import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

navy, green, warm = "#173a5b", "#007a70", "#bd4a24"
mpl.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "mathtext.fontset": "dejavusans",
        "font.size": 9,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.labelcolor": navy,
        "axes.edgecolor": "#8796a4",
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.titlepad": 9,
        "axes.titlesize": 10,
        "text.color": navy,
        "xtick.color": "#354c5d",
        "ytick.color": "#354c5d",
        "legend.frameon": False,
        "legend.fontsize": 8,
        "pdf.fonttype": 42,
        "axes.axisbelow": True,
        "grid.alpha": 0.6,
        "grid.color": "#d7e2e9",
    }
)


def save(fig, name):
    for ax in fig.axes:
        ax.grid(True, axis="y")
    fig.savefig(
        "figures/" + name + ".pdf",
        metadata={"CreationDate": None, "ModDate": None},
        bbox_inches="tight",
        pad_inches=0.15,
    )
    fig.savefig(
        "figures/" + name + ".png", dpi=300, bbox_inches="tight", pad_inches=0.15
    )
    plt.close(fig)


def curve(ax, x, y, color):
    ax.plot(
        x,
        y,
        "o-",
        ms=4,
        color=color,
        lw=1.25,
        markeredgecolor="white",
        markeredgewidth=0.5,
    )


def theory():
    z = pd.read_csv("results/bounds.csv")
    fig = plt.figure(figsize=(8.2, 5.25), layout="constrained")
    grid = fig.add_gridspec(2, 2, height_ratios=[1.17, 1], hspace=0.10, wspace=0.05)
    a = fig.add_subplot(grid[0, :])
    b = fig.add_subplot(grid[1, 0])
    c = fig.add_subplot(grid[1, 1])
    a.set_title("A    Additional dwell time from one bit on a star")
    j = z[(z.L <= 401) & (z.L >= 5.1)]
    curve(a, j.L, j.relative * 1e6, navy)
    a.set_xscale("log")
    cuts = [6, 10, 17, 26, 50, 100, 200, 400]
    a.set_xticks(cuts, labels=list(map(str, cuts)))
    a.set_xlabel("Mass ratio  $L$")
    a.set_ylabel("Relative gain (ppm)")
    val = z[z.L == 10].iloc[0].relative * 1e6
    a.annotate(
        f"{val:.2f} ppm at $L=10$",
        xy=(10, val),
        xytext=(13, 78),
        arrowprops={"arrowstyle": "->", "color": navy},
        fontsize=8,
    )
    a.set_ylim(-5, 205)
    b.set_title("B    Cubic onset")
    j = z[z.L < 6.01]
    curve(b, j.L - 5, j.cubic * 73728, green)
    b.set_xscale("log")
    b.set_ylabel(r"$73728\,\Delta H/(L-5)^3$")
    b.set_xlabel("$L-5$")
    c.set_title("C    Inverse-square tail")
    j = z[z.L >= 26]
    curve(c, j.L, j.square * 4, green)
    c.set_xscale("log")
    c.set_ylabel(r"$4L^2\,\Delta H$")
    c.set_xlabel("$L$")
    for ax in [b, c]:
        ax.axhline(1, color=warm, ls="--", lw=1)
        ax.set_ylim(0, 1.10)
    save(fig, "one_bit")


def plant():
    g = pd.read_csv("results/byjob.csv")
    fig, ((a, b), (c, d)) = plt.subplots(
        2, 2, figsize=(8.6, 5.55), layout="constrained"
    )
    a.set_title("A    Maximum over constrained edges")
    t = g[g.series == "paired"].groupby(["source", "L"]).worst.max().reset_index()
    for name, label, col in [
        ("bit", "One bit", green),
        ("matched", "Silent at the same dwell", warm),
    ]:
        j = t[t.source == name]
        a.plot(j.L, 1e6 * (j.worst - 1), "o-", lw=1.4, ms=4, color=col, label=label)
    a.axhline(0, ls="--", color=navy, lw=0.8)
    a.set_ylabel("Excess over limit (ppm)")
    a.set_xlabel("Mass ratio  $L$")
    a.set_xticks([10, 17, 26])
    a.legend(loc="center", bbox_to_anchor=(0.5, 0.48))
    b.set_title("B    Changes on random cases")
    f = pd.read_csv("results/paired_tests.csv")
    f = f[(f.quantity == "peak") & (f.reference == "matched")]
    ys = np.arange(len(f))[::-1]
    b.axvline(0, color=navy, lw=0.9, ls="--")
    b.errorbar(
        f.mean_change,
        ys,
        xerr=f.hi95 - f.mean_change,
        fmt="o",
        ms=4,
        capsize=3,
        color=green,
    )
    b.set_yticks(ys, labels=[f"L{L}   N{N}" for L, N in zip(f.L, f.N)], fontsize=8)
    b.set_xlabel("Paired change in peak (95% CI)")
    b.set_ylim(-0.5, len(f) - 0.5)
    c.set_title("C    Grid rounding without headroom")
    s = g[(g.series == "grid") & (~g.guard)].groupby("bits").fail.sum()
    c.bar(s.index, s, color=warm, width=1.35)
    for x, y in s.items():
        c.text(x, y + 0.35, str(y), ha="center", fontsize=8)
    c.set_ylim(0, 14)
    c.set_xticks(s.index)
    c.set_xlabel("Fractional bits in the increment")
    c.set_ylabel("Failures in 210 cases")
    d.set_title("D    Grid rounding with headroom")
    q = g[(g.series == "grid") & (g.guard)]
    d.axhline(0, color=navy, lw=0.9, ls="--")
    for name, group in q.groupby("L"):
        d.plot(
            group.bits,
            group.relative * 1e6,
            "o-",
            lw=1,
            ms=4,
            label=f"$L={name}$",
            color={10: navy, 17: green, 26: warm}[name],
        )
    d.set_xlabel("Fractional bits in the increment")
    d.set_ylabel("Gain vs. ideal silence (ppm)")
    d.set_xticks(s.index)
    d.legend(loc="lower right")
    save(fig, "sensitivity")


if __name__ == "__main__":
    Path("figures").mkdir(exist_ok=True)
    theory()
    plant()
    print("Figures saved")
