"""Vector and raster figures from the archived analysis and physical traces."""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
from hub import setup
from causal import dwell

mpl.rcParams.update(
    {
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.labelsize": 10.5,
        "font.size": 10,
        "font.family": "DejaVu Sans",
        "pdf.fonttype": 42,
        "axes.edgecolor": "#8a9aa0",
        "axes.labelcolor": "#264256",
        "text.color": "#193546",
        "xtick.color": "#41515b",
        "ytick.color": "#41515b",
        "lines.linewidth": 2.1,
        "legend.frameon": False,
    }
)
navy = "#174563"
teal = "#007D73"
copper = "#BA5227"
gray = "#758998"


def save(fig, name):
    fig.savefig(
        "figures/" + name + ".pdf", metadata={"CreationDate": None, "ModDate": None}
    )
    fig.savefig("figures/" + name + ".png", dpi=230)
    plt.close(fig)


def frame(label1, label2):
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.2, 4.0))
    fig.subplots_adjust(left=0.080, right=0.976, bottom=0.18, top=0.86, wspace=0.31)
    for ax, label in zip((a, b), (label1, label2)):
        ax.set_title(label, loc="left", pad=14, fontweight="bold", fontsize=12)
        ax.grid(axis="y", lw=0.65, color="#d6e0e5")
        ax.set_axisbelow(True)
    return fig, a, b


def laws():
    fig, a, b = frame(
        "A    Same actuators, different velocity constraints",
        "B    Gain over silence at mass ratio 4",
    )
    L = np.linspace(3, 5, 801)
    a.plot(
        L,
        [1 / (2 + (1 - 1 / x) * setup(1 / x)[1]) for x in L],
        color=teal,
        label="Star, any N ≥ 4",
    )
    a.plot(L, [dwell(1 / x, 4) for x in L], color=copper, label="All pairs, N = 4")
    a.plot(L, (3 * L - 1) / (8 * (L - 1)), color=navy, ls="--", label="Silent startup")
    for val, txt, y in [(3.1634424, "3.163", 0.469), (2 + np.sqrt(5), "4.236", 0.488)]:
        a.vlines(val, y + 0.002, 0.5, ls=":", color=gray, lw=1.1)
        a.text(val, y, txt, fontsize=9.4, ha="center", va="top")
    a.set(
        xlim=(2.98, 5.02),
        ylim=(0.426, 0.504),
        xlabel="Mass ratio  L",
        ylabel="Limiting dwell ratio  H",
    )
    a.xaxis.set_major_locator(MultipleLocator(0.5))
    a.legend(loc="lower left", fontsize=9.2, borderaxespad=0.5)
    tab = pd.read_csv("results/exact.csv").query("L==4 and 4<=N<=11")
    b.plot(
        tab.N, np.full(len(tab), 1 / 24), "-s", color=teal, label="Star, exact", ms=5
    )
    b.plot(
        tab.N,
        tab.old_bound,
        "--o",
        color=gray,
        label="All pairs, previous upper bound",
        ms=4,
    )
    b.plot(tab.N, tab.gain, "-o", color=copper, label="All pairs, exact", ms=5)
    b.set(
        yscale="log",
        xlabel="Number of arms  N",
        ylabel="Absolute increase in  H",
        ylim=(1e-22, 1.5),
        xticks=tab.N,
        yticks=10.0 ** np.arange(-20, 1, 4),
    )
    b.legend(loc="lower left", fontsize=9.1)
    b.annotate(
        r"$5.42\times10^{-20}$",
        (10, 5.421e-20),
        xytext=(9.39, 4e-13),
        arrowprops={"arrowstyle": "->", "color": copper},
        color=copper,
        fontsize=9.5,
    )
    save(fig, "constraints")


def data():
    fig, a, b = frame(
        "A    Peak torque on the same 384 random teams",
        "B    A star can violate the all-pairs tolerance",
    )
    x = pd.read_csv("results/runs.csv").query(
        "N==4 and L==4 and tag in ('main','repeat','effort') and kind=='random'"
    )
    p = x.pivot(index=["seed", "sample"], columns="source", values="torque")
    a.plot([0, 14], [0, 14], ls="--", color=gray, lw=1)
    for s, k in [
        (p.economy < p.ordered, teal),
        (p.economy > p.ordered, copper),
        (p.economy == p.ordered, navy),
    ]:
        a.scatter(
            p.ordered[s], p.economy[s], s=13, color=k, alpha=0.64, edgecolor="none"
        )
    end = max(p.ordered.max(), p.economy.max()) * 1.06
    a.set(
        xlim=(0, end),
        ylim=(0, end),
        xlabel="Original ordered policy",
        ylabel="Feasible torque projection",
    )
    a.text(
        0.04,
        0.94,
        "311 lower  /  35 higher  /  38 tied",
        transform=a.transAxes,
        va="top",
        fontsize=9.2,
    )
    x = pd.read_csv("results/hub_runs.csv").query("job==6")
    k = int(x.loc[x.all_pairs.idxmax(), "sample"])
    with np.load("results/traces/hub_06.npz") as tr:
        t = np.r_[0, tr["times"] / x.h.iloc[0]]
        v = np.concatenate([np.zeros((1, 48, 2)), tr["states"][:, k, :, 2:]]) / 1e-5
    t = t[:6]
    v = v[:6]
    b.plot(
        t,
        abs(v - v[:, :1]).max((1, 2)),
        "o-",
        color=teal,
        label="Hub–leaf maximum",
        ms=5,
    )
    b.plot(
        t,
        np.ptp(v, axis=1).max(1),
        "s--",
        color=copper,
        label="All-pairs diameter",
        ms=4,
    )
    b.axhline(1, lw=1.1, color=navy, ls=":", label="Tolerance")
    b.set(
        xlabel=r"Time in hold lengths  $t/h$",
        ylabel=r"Velocity discrepancy  /  $\epsilon$",
        xlim=(-0.04, 4.08),
        ylim=(-0.03, 2.1),
    )
    b.legend(loc="lower right", fontsize=9)
    b.text(
        0.025,
        0.96,
        "48 arms, L = 4, sample %d" % k,
        transform=b.transAxes,
        va="top",
        fontsize=9.3,
    )
    print("example hub_06", k, "breakpoint times", t)
    save(fig, "physical")


if __name__ == "__main__":
    laws()
    data()
