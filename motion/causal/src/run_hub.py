"""Only hub-leaf velocity differences are constrained. One scalar broadcast."""

from pathlib import Path
from itertools import product
from fractions import Fraction as F
import numpy as np, pandas as pd, json
from hub import setup


def worlds(q, N, seed):
    n = 42
    rng = np.random.default_rng(seed)
    k = rng.uniform(float(q), 1, (n, N))
    xi = rng.uniform(-1, 1, k.shape)
    d = rng.uniform(-0.3025, -0.2975, k.shape)
    B = rng.uniform(0.8, 1.2, k.shape)
    beta = rng.uniform(-0.002, 0.002, k.shape)
    label = np.array(["random"] * n, dtype="U12")
    G, p = setup(q)
    for side in [0, 1]:
        k[side, :2] = [1.0, float(q)][:: 1 - 2 * side]
        xi[side, :2] = [-1.0, 1.0][:: 1 - 2 * side]
        label[side] = "initial"
    for j, gains in enumerate(product([q, F(1)], repeat=3), 2):
        label[j] = "star_face"
        for i in range(N):
            g = gains[min(i, 2)] if i < 3 else (q if i % 2 else F(1))
            a = p * q + 1 if i <= 1 else p - 1
            k[j, i] = g
            xi[j, i] = g * p - a
    assert abs(xi).max() <= 1
    P = np.stack(
        [1 / k + d * d / B, 1 / B, -d / B, xi / k - d * beta / B, beta / B], axis=-1
    )
    E = rng.uniform(-1, 1, (15, n, N, 2))
    E[:, :10] = np.sign(E[:, :10])
    return label, P, E


def main():
    from plant import run, SEED

    jobs = []
    frames = []
    for n in (4, 16, 48):
        for L in (4.0, 5.0, 6.4):
            opts = dict(
                N=n,
                L=L,
                seed=SEED + 600 + n,
                source="hub",
                bits=26,
                noise=1e-18,
                gamma=2.0e-7,
                scale=0.999991,
                sub=4,
                kick=4.0e-6,
            )
            j = len(jobs)
            jobs.append(opts)
            df, tape = run(**opts)
            for key, v in opts.items():
                df[key] = v
            df["job"] = j
            frames.append(df)
            np.savez_compressed("results/traces/hub_%02d.npz" % j, **tape)
    Path("results/hub_jobs.json").write_text(json.dumps(jobs, indent=1) + "\n")
    df = pd.concat(frames, ignore_index=True)
    df["pair_ok"] = df.all_pairs <= 1
    df.to_csv("results/hub_runs.csv", index=False)
    table = (
        df.groupby(["job", "N", "L"])
        .agg(
            count=("sample", "size"),
            ok=("motion_ok", "sum"),
            pair_ok=("pair_ok", "sum"),
            edge=("peak", "max"),
            pair=("all_pairs", "max"),
            torque=("torque", "max"),
            risk=("risk", "max"),
        )
        .reset_index()
    )
    print(table.to_string(index=False))
    table.to_csv("results/hub_summary.csv", index=False)


if __name__ == "__main__":
    main()
