"""Fixed schedule for paired comparisons and stresses. No random hyperparameter fit."""

import json
from pathlib import Path
from plant import run, SEED, np, pd


def plan():
    jobs = []

    def add(tag, N, L, **kw):
        opts = dict(
            N=N,
            L=L,
            source="ordered",
            seed=SEED,
            ratio="shared",
            bits=26,
            noise=1.0e-18,
            gamma=2.0e-7,
            scale=0.999991,
            sub=4,
            kick=4.0e-6,
        )
        opts.update(kw)
        jobs.append([tag, opts])

    for n, L in [(3, 4), (3, 4.75), (4, 4), (5, 4), (6, 4)]:
        add("main", n, L)
        add("main", n, L, source="local")
        add("own", n, L, source="local", ratio="own")
        add("missing", n, L, source="nominal")
        add("above", n, L, scale=1.0001)
        add("fine", n, L, sub=16)
    for seed in range(SEED + 1, SEED + 6):
        for mode in ("ordered", "local", "nominal"):
            add("repeat", 4, 4, seed=seed, source=mode)
    for n in (3, 4, 6):
        for bits in [8, 12, 16, 20, 32]:
            add("bits", n, 4, bits=bits)
        for noise, g in [(1e-16, 2e-7), (1e-14, 2e-7), (1e-14, 2e-5), (1e-12, 0.002)]:
            add("noise", n, 4, noise=noise, gamma=g)
    for n, L in [(3, 4), (3, 4.75), (4, 4), (5, 4), (6, 4)]:
        add("effort", n, L, source="nearest")
        add("effort", n, L, source="economy")
    for seed in range(SEED + 1, SEED + 6):
        for mode in ("nearest", "economy"):
            add("effort", 4, 4, seed=seed, source=mode)
    for n in (3, 4, 6):
        add("margin", n, 4, noise=1e-14, gamma=2e-5, scale=0.9995)
        add("margin", n, 4, noise=1e-12, gamma=1.0e-4, scale=0.993)
    return jobs


def main():
    jobs = plan()
    Path("results/jobs.json").write_text(json.dumps(jobs, indent=1) + "\n")
    frames = []
    for j, (tag, kw) in enumerate(jobs):
        df, tape = run(**kw)
        for k, v in kw.items():
            df[k] = v
        df["tag"] = tag
        df["job"] = j
        frames.append(df)
        np.savez_compressed("results/traces/%02d.npz" % j, **tape)
        print(
            j,
            tag,
            kw["N"],
            kw["source"],
            "motion fails",
            (~df.motion_ok).sum(),
            "/",
            len(df),
            "peak",
            round(df.peak.max(), 9),
            "risk max",
            round(df.risk.max(), 2),
            "torque",
            round(df.torque.max(), 3),
            flush=True,
        )
    df = pd.concat(frames, ignore_index=True)
    df.to_csv("results/runs.csv", index=False)
    df.groupby(
        [
            "job",
            "tag",
            "N",
            "L",
            "source",
            "ratio",
            "scale",
            "bits",
            "noise",
            "gamma",
            "seed",
            "sub",
        ]
    ).agg(
        count=("sample", "size"),
        passed=("motion_ok", "sum"),
        max_peak=("peak", "max"),
        max_torque=("torque", "max"),
        max_risk=("risk", "max"),
        mean_risk=("risk", "mean"),
        mean_effort=("work", "mean"),
    ).reset_index().to_csv(
        "results/summary.csv", index=False
    )


if __name__ == "__main__":
    main()
