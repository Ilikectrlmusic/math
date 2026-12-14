"""Check archived measurements against summary rows; independent model replay."""

import numpy as np
import pandas as pd
from scipy.integrate import solve_ivp
from scipy.stats import ttest_1samp, t
import sys

sys.path.insert(
    0, str(__import__("pathlib").Path(__file__).resolve().parents[1] / "src")
)
from certify import exact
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
            k = (opts["seed"], opts["w"], opts["N"])
            if opts["series"] == "paired":
                if k in previous:
                    p, e = previous[k]
                    assert np.array_equal(p, d["P"]) and np.array_equal(e, d["errors"])
                else:
                    previous[k] = d["P"], d["errors"]
            # Reconstruct the first changed command from the local reading, and just one center bit.
            cc = json.loads(Path("results/candidates.json").read_text())
            w = opts["w"]
            params = exact(str(w), cc[str(w)])
            q = 1 / (w * w + 1)
            h = frame.h.iloc[0]
            u = d["commands"][0, ..., 0]
            scale = (1 + 2 * opts["noise"] / h) if opts["guard"] else 1.0
            beta = (d["observed"][0, ..., 0] * 2 / h).clip(q * u - 1, u + 1)
            scale_u = u / scale
            beta_normal = beta / scale
            l = np.maximum(q, (beta_normal - 1) / scale_u)
            r = np.minimum(1, (beta_normal + 1) / scale_u)
            if opts["source"] in ("bit", "common"):
                msg = (2 * beta_normal[:, 0] > float(params["threshold"])).astype(int)
                assert np.array_equal(msg, d["bit"])
                assert np.allclose(
                    scale * np.where(msg, float(params["yp"]), float(params["ym"])),
                    d["targets"],
                    rtol=0,
                    atol=2e-15,
                )
            delta = d["commands"][2, ..., 0] - u
            demand = 2 * (frame.target.to_numpy()[:, None] - 2 * beta) / (l + r)
            resolution = 2.0 ** (-opts["bits"])
            minimum = opts["kick"]
            if not opts["exploratory"]:
                minimum = np.ceil(minimum / resolution) * resolution
                assert (
                    np.max(abs(delta / resolution - np.rint(delta / resolution)))
                    < 0.002
                )
            assert np.min(abs(delta)) >= minimum - 1e-13
            assert (
                np.max(
                    abs(delta - demand)
                    - np.maximum(resolution / 2, minimum - abs(demand))
                )
                < 1.0e-11
            )
            assert np.max(abs(d["slopes"] - beta)) < 2e-15
            assert np.max(abs(d["commands"][0] - d["commands"][1])) == 0
            assert np.max(abs(d["commands"][:3, ..., 1])) == 0
            source = opts["source"]
            if source in ("bit", "matched", "silent") and opts["series"] == "paired":
                # Opposing startup corners saturate the analytic predicted max.
                S, G = map(float, (params["S"], params["G_upper"]))
                pred = h / 1e-5 * (G if source == "bit" else S)
                assert abs(pred - frame.peak.max()) < 2e-10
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
    assert len(raw) == 13650 and len(checks) == 195 and not raw.isna().any().any()
    assert main[main.source.isin(["bit", "silent"])].motion_ok.all()
    assert raw[raw.guard].motion_ok.all()
    assert not main[main.source == "matched"].motion_ok.all()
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
    stats = []
    for (w, N), g in main[main.kind == "random"].groupby(["w", "N"]):
        for metric in ("peak", "work", "risk"):
            p = g.pivot(index=["seed", "sample"], columns="source", values=metric)
            for base in ["matched", "silent"]:
                diff = p.bit - p[base]
                n = len(diff)
                assert n == 144
                s = diff.std()
                lo, hi = t.interval(
                    0.95, df=n - 1, loc=diff.mean(), scale=s / np.sqrt(n)
                )
                pv = ttest_1samp(diff, 0).pvalue
                stats.append(
                    (
                        1 + w * w,
                        N,
                        metric,
                        base,
                        n,
                        p.bit.mean(),
                        p[base].mean(),
                        diff.mean(),
                        s,
                        lo,
                        hi,
                        pv,
                    )
                )
    summary = pd.DataFrame(
        stats,
        columns=[
            "L",
            "N",
            "quantity",
            "reference",
            "n",
            "bit",
            "ref",
            "mean_change",
            "sd_change",
            "lo95",
            "hi95",
            "p",
        ],
    )
    summary["p_adjusted"] = np.minimum(1, len(summary) * summary.p)
    summary.to_csv("results/paired_tests.csv", index=False)
    print(
        summary.query("quantity=='peak' and reference=='matched'").to_string(
            index=False
        )
    )
    changes = []
    for (w, sub), a in raw[raw.series == "step"].groupby(["w", "sub"]):
        b = main[
            (main.w == w) & (main.N == 8) & (main.seed == 2741) & (main.source == "bit")
        ]
        assert len(a) == len(b) == 70
        peak = np.max(abs(a.peak.values - b.peak.values))
        err = np.max(abs(a.error.values - b.error.values))
        assert peak < 1e-8
        changes.append((w, sub, peak, err))
    print("step (w, sub, peak, error)", changes)
    pd.DataFrame(changes, columns=["w", "sub", "peak_diff", "est_error_diff"]).to_csv(
        "results/steps.csv", index=False
    )


if __name__ == "__main__":
    audit()
