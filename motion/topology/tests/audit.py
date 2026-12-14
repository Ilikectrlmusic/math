"""Check archived measurements against summary rows; independent model replay."""

import numpy as np
import pandas as pd
from scipy.integrate import solve_ivp
from scipy.stats import ttest_1samp
from pathlib import Path
import json


def replay(data, idx):
    # No use of the original dynamics routine. Batched matrix solve and DOP853.
    P = data["P"][idx]
    a, b, c, f, g = P.T
    y = np.zeros((len(P), 4))
    time = 0.0
    err = 0
    for t, U, X in zip(data["times"], data["commands"][:, idx], data["states"][:, idx]):

        def ode(_, flat):
            state = flat.reshape(-1, 4)
            x, z, v, w = state.T
            off = c * np.cos(x - z)
            m = np.array([[a, off], [off, b]]).transpose(2, 0, 1)
            u = U - np.column_stack(
                (
                    c * np.sin(x - z) * w * w + f * np.cos(x),
                    -c * np.sin(x - z) * v * v + g * np.cos(z),
                )
            )
            dv = np.linalg.solve(m, u[..., None])[..., 0]
            return np.column_stack((state[:, 2:], dv)).ravel()

        sol = solve_ivp(
            ode, (time, t), y.ravel(), method="DOP853", atol=1e-18, rtol=3e-13
        )
        assert sol.success
        y = sol.y[:, -1].reshape(-1, 4)
        err = max(err, np.max(abs(y - X)))
        time = t
    return err


def audit():
    raw = pd.read_csv("results/raw.csv.gz", float_precision="round_trip")
    main = raw.query("series=='paired'")
    checks = []
    previous = {}
    for opts in json.loads(Path("results/jobs.json").read_text()):
        job = opts["job"]
        with np.load("results/tapes/" + job + ".npz") as d:
            frame = raw[raw.job == job].reset_index(drop=True)
            assert len(frame) == len(d["P"])
            v = d["states"][..., 2:]
            i, j = d["edges"]
            peak = (abs(v[:, :, i] - v[:, :, j]).max((0, 2, 3))) / 1e-5
            assert np.allclose(
                frame.peak, d["peaks"][-1].max(1), atol=1e-13, rtol=1e-13
            )
            assert np.all(frame.peak >= peak - 1e-13)
            assert np.allclose(d["observed"], v + d["errors"], atol=0, rtol=0)
            assert np.max(abs(d["errors"])) <= opts["noise"]
            assert np.allclose(
                abs(d["estimate"] - d["P"]).max((1, 2)),
                frame.error,
                atol=1e-25,
                rtol=1e-13,
            )
            assert np.allclose(
                (d["commands"] ** 2).sum((2, 3)).T @ np.diff(d["times"], prepend=0),
                frame.work,
                rtol=1e-13,
                atol=1e-16,
            )
            k = (opts["seed"], opts["k"], opts["extra"], opts["L"])
            if opts["series"] == "paired":
                if k in previous:
                    p, e = previous[k]
                    assert np.array_equal(p, d["P"]) and np.array_equal(e, d["errors"])
                else:
                    previous[k] = d["P"], d["errors"]
            sample = int(frame.peak.idxmax())
            err = replay(d, sample)
            assert err < 1e-14
            checks.append((job, sample, float(frame.peak.max()), err))
    print(
        "replayed jobs",
        len(checks),
        "max sample state error",
        max(v[-1] for v in checks),
    )
    pd.DataFrame(checks, columns=["job", "argmax_peak", "peak", "dop853_abs"]).to_csv(
        "results/replay.csv", index=False
    )
    for method in ["silent", "adaptive", "tree"]:
        chosen = main[main.source == method]
        assert len(chosen) == 1710 and chosen.motion_ok.all()
    print("paired motion tests")
    print(
        main.groupby("source").agg(
            {
                "motion_ok": ["sum", "size"],
                "peak": "max",
                "risk": "max",
                "torque": "max",
            }
        )
    )
    x = main[main.kind == "random"]
    delta = []
    for key, grp in x.groupby(["k", "extra", "L"]):
        paired = grp.pivot(index=["seed", "sample"], columns="source", values="peak")
        change = paired.adaptive - paired.tree
        p = ttest_1samp(change, 0).pvalue
        delta.append(
            (
                *key,
                len(change),
                paired.tree.mean(),
                paired.adaptive.mean(),
                change.mean(),
                p,
            )
        )
    df = pd.DataFrame(
        delta,
        columns=["k", "extra", "L", "n", "tree", "adaptive", "change", "two_sided_p"],
    )
    df["bonferroni_5"] = np.minimum(1, 5 * df.two_sided_p)
    df.to_csv("results/paired_tests.csv", index=False)
    print(df.to_string(index=False))
    for candidate, record in [("j015", "j069"), ("j015", "j070"), ("j082", "j094")]:
        a = raw[raw.job == candidate]
        b = raw[raw.job == record]
        assert a.seed.iloc[0] == b.seed.iloc[0] and a.source.iloc[0] == b.source.iloc[0]
        err = np.max(abs(a.peak.values - b.peak.values))
        print("step sensitivity", candidate, record, err)
        assert err < 1e-7
    assert len(raw) == 10970 and not raw.isnull().any().any()


if __name__ == "__main__":
    audit()
