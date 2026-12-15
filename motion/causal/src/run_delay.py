"""C8. All data traverse a nonzero lag. The three policies share physical samples."""

import json
from pathlib import Path
from fractions import Fraction as F
from itertools import product
from plant import run, SEED, np, pd


def check(t):
    W = 40 * (1 + t) / (12 + 17 * t)
    limit = 24 * (1 + t) ** 2 / (12 + 17 * t)
    rows = []
    for a, b, k, l in product([-1, 1], [-1, 1], [F(1, 4), F(1)], [F(1, 4), F(1)]):
        s = (1 - k * W) * a
        y = a + (1 + t) * s
        v = (2 + t) * b + l * (y - (2 + t) * b) * F(8, 5)
        gaps = (abs(a - b), abs(a + t * s - (1 + t) * b), abs(y - v))
        rows.append(
            [str(t), a, b, str(k), str(l), str(W), *(str(z) for z in gaps), str(limit)]
        )
        assert max(gaps) <= limit
    assert max(F(r[7]) for r in rows) == max(F(r[8]) for r in rows) == limit
    return rows


def main():
    rows = []
    jobs = []
    frames = []
    for t, n in [(F(1, 20), 40), (F(1, 10), 20), (F(1, 8), 16), (F(3, 20), 14)]:
        rows.extend(check(t))
        assert n >= 2 * ((t.denominator + t.numerator - 1) // t.numerator)
        duty = (12 + 17 * t) / (24 * (1 + t) ** 2)
        assert duty > F(11, 24)
        P = None
        for policy in ["predict", "timed", "stale"]:
            j = len(jobs)
            cfg = dict(
                N=n,
                L=4,
                seed=SEED + n + 800,
                source=policy,
                lag=float(t),
                gamma=1.0e-5,
                scale=0.99994,
                bits=26,
                noise=1.0e-18,
                sub=4,
                kick=4.0e-6,
            )
            jobs.append(cfg)
            df, tape = run(**cfg)
            if P is None:
                P = tape["P"]
            assert np.array_equal(P, tape["P"])
            z = tape["times"]
            u = tape["commands"]
            v = tape["observed"]
            h = df.h.iloc[0]
            assert abs(z[3] - z[2] - float(t) * h) < 1.0e-16
            assert np.array_equal(u[2], u[3]) and np.all(u[3, :, 1:] == 0)
            assert np.array_equal(u[3, :, 0], u[4, :, 0])
            # Recompute the packet without access to the future.
            a = (v[0, :, 0, 0] / (h / 2)).clip(-1, 1)
            post = (v[2, :, 0, 0] - v[1, :, 0, 0]) / (h * cfg["gamma"])
            w = cfg["lag"] + cfg["gamma"]
            pred = a + post * (1 if policy == "stale" else 1 + w)
            assert np.array_equal(
                np.rint(pred.clip(-8, 8) * 2**26) / 2**26, tape["packet"]
            )
            np.savez_compressed("results/traces/delay_%02d.npz" % j, **tape)
            df["job"] = j
            df["limit"] = float(duty)
            for k, x in cfg.items():
                df[k] = x
            frames.append(df)
    pd.DataFrame(
        rows, columns=["lag", "a", "b", "k", "l", "W", "at1", "arrival", "end", "bound"]
    ).to_csv("results/delay_vertices.csv", index=False)
    Path("results/delay_jobs.json").write_text(json.dumps(jobs, indent=1) + "\n")
    df = pd.concat(frames, ignore_index=True)
    df.to_csv("results/delay_runs.csv", index=False)
    table = (
        df.groupby(["job", "source", "N", "lag", "limit"])
        .agg(
            count=("sample", "size"),
            ok=("motion_ok", "sum"),
            edge=("peak", "max"),
            pair=("all_pairs", "max"),
            risk=("risk", "max"),
            torque=("torque", "max"),
        )
        .reset_index()
    )
    table.to_csv("results/delay_summary.csv", index=False)
    print(table.to_string(index=False))


if __name__ == "__main__":
    main()
