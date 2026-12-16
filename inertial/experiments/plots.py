"""Build all paper illustrations and typeset tables."""

from pathlib import Path
import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, pandas as pd
from src.restart import plant

mpl.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 8.2,
        "legend.fontsize": 7.5,
        "axes.titlesize": 9,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#758489",
        "axes.axisbelow": True,
        "axes.labelcolor": "#182f41",
        "text.color": "#182f41",
        "axes.titlecolor": "#182f41",
        "xtick.labelsize": 7.6,
        "ytick.labelsize": 7.6,
        "xtick.color": "#344b59",
        "ytick.color": "#344b59",
        "lines.linewidth": 1.65,
        "legend.frameon": False,
        "legend.handlelength": 1.65,
        "legend.borderpad": 0.14,
        "pdf.fonttype": 42,
        "svg.fonttype": "none",
        "svg.hashsalt": "phase",
    }
)
navy, teal, red, purple, gray = "#19496a", "#007d77", "#bd4625", "#76518a", "#606c74"


def axes(left, right, h=2.43):
    global f, a, b
    f, (a, b) = plt.subplots(1, 2, figsize=(7.04, h), layout="constrained")
    for ax, t in zip([a, b], ["(a)  " + left, "(b)  " + right]):
        ax.set_title(t, pad=6)
        ax.grid(axis="y", linewidth=0.45, color="#dce5e7")
        ax.tick_params(length=2.7)


def save(k):
    for ext in ["pdf", "svg", "png"]:
        f.savefig(
            "figures/" + k + "." + ext,
            dpi=400,
            bbox_inches="tight",
            pad_inches=0.02,
            metadata={"CreationDate": None}
            if ext == "pdf"
            else ({"Date": None} if ext == "svg" else None),
        )
    plt.close(f)


def band():
    p = np.linspace(0.351, 0.433, 610)
    z = [plant(t)[0] for t in p]
    X = np.array([v.weight(0.98) for v in z])
    Y = np.array([v.R for v in z])
    pd.DataFrame(dict(p=p, theta=X, R=Y)).to_csv("results/spectrum_plot.csv", index=False)
    axes("Average contraction", "Burst growth")
    for j, (ax, y, c, text) in enumerate([(a, X, teal, "0.387162"), (b, Y, red, "0.404837")]):
        ax.plot(p, y, color=c)
        ax.set_xlabel("Scaled mode  $p$")
        ax.set_ylabel([r"Change fraction  $\rho_p / h_p$", r"One-frame norm  $R_p$"][j])
        for x in [0.38716174, 0.40483695]:
            ax.axvline(x, color=gray, lw=0.85, ls=":")
        i = y.argmin() if not j else y.argmax()
        ax.scatter(p[i], y[i], s=24, color=c, edgecolors="white", lw=0.6, zorder=4)
        ax.annotate(
            "$p$ = " + text,
            (p[i], y[i]),
            xytext=(6, 28) if not j else (-80, -34),
            textcoords="offset points",
            color=c,
            arrowprops=dict(arrowstyle="-", color=c, lw=0.8),
        )
        ax.margins(y=0.11)
    save("modes")


def limit():
    t = pd.read_csv("results/laws.csv")
    axes("Finite bounds, spectral band", "Ratio to the leading term")
    for name, c, m in [("restart", navy, "o"), ("gain", red, "s")]:
        d = t.query('budget==@name and example=="family"')
        a.loglog(
            d.B,
            d.upper,
            marker=m,
            ms=3.8,
            markevery=2,
            color=c,
            label=name.capitalize() + " upper",
        )
        a.loglog(d.B, d.lower, color=c, lw=1.15, ls="--", label=name.capitalize() + " lower")
        b.semilogx(
            d.s,
            d.scaled_ub,
            marker=m,
            ms=3.8,
            markevery=2,
            color=c,
            label=name.capitalize() + " upper",
        )
        b.semilogx(
            d.s, d.scaled_lb, color=c, ls="--", lw=1.15, label=name.capitalize() + " lower"
        )
    a.set(xlabel="Logarithmic cap  $B$", ylabel="Excess weighted intervention")
    a.legend(loc="lower left")
    b.set(xlabel="Free frames  $s$", ylabel=r"Excess $\times B/(\kappa\,a)$")
    b.axhline(1, color=gray, lw=0.75)
    b.legend(loc="upper right")
    save("limit")


def memory():
    d = pd.read_csv("results/memory.csv")
    axes("Calendar implementation", "Scaled excess intervention")
    for k, c, name in [("unit", navy, "Unit intercept"), ("irr", red, "Irrational intercept")]:
        z = d[d.example == k]
        a.loglog(z.s, z.scaled_states, ".-", label=name, color=c)
        b.semilogx(z.s, z.scaled_gap, ".-", color=c, label=name)
        b.axhline(z.constant.iloc[0], ls="--", lw=0.9, color=c)
    a.set(xlabel="Even free length  $s$", ylabel="Constructed states / $s$")
    b.set(xlabel="Even free length  $s$", ylabel=r"$s(c_{\rm cal}-1/2)$")
    a.legend(loc="upper left")
    b.legend(loc="lower right")
    save("memory")


def delay():
    d = pd.read_csv("results/delay.csv")
    axes("Delayed alternating requests", "Cost of longer free runs")
    for k, c, name, m in [
        ("prefix", red, "Prefix only", "o"),
        ("previous", purple, "Credit", "+"),
        ("greedy", teal, "Guard", "s"),
        ("rolling", navy, "Rolling", "x"),
    ]:
        u = d[d.policy == k]
        a.plot(u.wait, u.log_peak, marker=m, ms=4, color=c, label=name)
    a.legend(loc="upper left")
    a.set(xlabel="Initial zero requests", ylabel=r"$\log_{10}$ forced peak")
    df = pd.read_csv("results/services.csv")
    for k, c, name in [("greedy", teal, "Guard"), ("last", navy, "Calendar")]:
        r = df.query("profile=='iid' and policy==@k")
        b.plot(r.edits, r.log_peak, marker="o", ms=4, color=c, label=name)
        for x, y, s in zip(r.edits, r.log_peak, r.s):
            if s in [8, 16, 32]:
                b.annotate(
                    f"{int(s)}", (x, y), xytext=(4, 1), textcoords="offset points", color=c
                )
    b.legend(loc="upper center")
    b.set(
        xlabel="Mean edit fraction, i.i.d.",
        ylabel=r"Mean $\log_{10}$ forced peak",
        xlim=(0.373, 0.455),
    )
    save("delay")


names = dict(
    direct="Direct",
    lock="Fixed",
    dwell="Dwell",
    prefix="Prefix",
    previous="Credit",
    rolling="Rolling",
    matched="Matched",
    last="Calendar",
    greedy="Guard",
    vote="Vote",
    no_internal="Omit I",
    no_whole="Omit II",
    no_suffix="Omit III",
)


def tables():
    d = pd.concat([pd.read_csv("data/validation" + k + ".csv") for k in ("", "_match")])
    h = d.groupby(["policy", "profile"])
    axes("Paired edit differences", "Paired forced-peak differences", h=2.75)
    p = pd.read_csv("results/validation_alltests.csv")
    for j, (ax, t) in enumerate([(a, "edit"), (b, "log10_gain")]):
        ax.axvline(0, color=gray, lw=0.9, ls="--")
        ax.grid(False)
        for key, c, name in [
            ("iid", navy, "i.i.d."),
            ("skew", red, "Skewed"),
            ("persistent", teal, "Persistent"),
        ]:
            z = p.query("profile==@key and metric==@t")
            y = np.arange(len(z)) + dict(iid=0.21, skew=0, persistent=-0.21)[key]
            ax.errorbar(
                z["mean"],
                y,
                xerr=np.array([z["mean"] - z.lo, z.hi - z["mean"]]),
                color=c,
                ms=3,
                fmt="o",
                elinewidth=1,
                capsize=1.4,
                label=name,
            )
        ax.set_yticks(np.arange(len(z)), labels=[names[k] for k in z.k])
        ax.set_ylim(-1.5, 5.65)
        ax.set_xlabel("Guard minus comparator" + ("" if j == 0 else "  (log scale)"))
        ax.legend(loc="lower center", ncol=3, columnspacing=0.34, handletextpad=0.1, fontsize=6.9)
    save("paired")
    rows = []
    iid = []
    compact = []
    for k in names:
        row = [names[k]]
        for profile in ["iid", "persistent", "alternating", "bursts", "skew", "all_one"]:
            v = h.get_group((k, profile)).edit
            row.append(f"{v.mean():.4f}")
        rows.append(" & ".join(row))
        z = h.get_group((k, "iid"))
        cols = ["edit", "log10_gain", "log10_energy", "log10_end", "log10_peak"]
        iid.append(
            " & ".join(
                [names[k]]
                + ["$" + f"{z[v].mean():.3f}" + r"\pm" + f"{z[v].std():.3f}$" for v in cols]
            )
        )
        if k in list(names)[2:10]:
            compact.append(
                " & ".join([names[k], *row[1:3], row[5], f"{z.log10_gain.mean():.2f}"])
            )
    for k, v in [("edits", rows), ("iid", iid), ("compact", compact)]:
        Path("paper/tables/" + k + ".tex").write_text("".join(r + " " + r"\\" + "\n" for r in v))


if __name__ == "__main__":
    band()
    limit()
    memory()
    delay()
    tables()
    print("Five vector figures, 400 dpi PNGs and three tables generated.")
