"""Replay held commands independently with DOP853; check inverses and all raw tables."""

from pathlib import Path
import numpy as np, pandas as pd
import sys, random, json
from fractions import Fraction as F
from scipy.integrate import solve_ivp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from causal import inverse, frontier, nearest, cut


def test_inverse():
    r = random.Random(46203)
    for n in range(1, 9):
        for _ in range(36):
            tail = [
                (F(r.randrange(-14, 15), 13), F(r.randrange(1, 11), 10))
                for j in range(n)
            ]
            G = F(r.randrange(1, 16), 11)
            x = F(r.randrange(-14, 15), 9)
            assert frontier(tail, G, inverse(tail, G, x)) == x
            assert inverse(tail, G, frontier(tail, G, x)) == x
    print("two-sided inverse identities, exact rationals:", 2 * 8 * 36)


def derivative(y, p, u):
    # Independent mass-matrix solve. No call to the RK4 implementation.
    Q = y.reshape(-1, 4)
    x, z, v, w = Q.T
    a, b, c, f, g = p.T
    joint = c * np.cos(x - z)
    M = np.stack((a, joint, joint, b), axis=1).reshape(-1, 2, 2)
    d = c * np.sin(x - z)
    load = np.stack([f * np.cos(x) + d * w * w, g * np.cos(z) - d * v * v], axis=1)
    acc = np.linalg.solve(M, (u - load)[..., None])[..., 0]
    return np.column_stack((v, w, acc)).ravel()


def run():
    df = pd.read_csv("results/runs.csv", float_precision="round_trip")
    jobs = json.loads(Path("results/jobs.json").read_text())
    cache = {}
    rows = []
    for j, (tag, opt) in enumerate(jobs):
        with np.load("results/traces/%02d.npz" % j) as t:
            times, force, state, obs, order, P, signals, est, errors = [
                t[k]
                for k in (
                    "times",
                    "commands",
                    "states",
                    "observed",
                    "order",
                    "P",
                    "peaks",
                    "estimate",
                    "errors",
                )
            ]
        key = (opt["N"], opt["L"], opt["seed"])
        if key in cache:
            assert np.array_equal(cache[key], P)
        else:
            cache[key] = P
        assert np.array_equal(obs, state[..., 2:] + errors)
        assert abs(errors).max() <= opt["noise"]
        assert np.all(np.sort(order, axis=1) == np.arange(opt["N"]))
        group = df.query("job==@j").sort_values("sample")
        h = group.h.iloc[0]
        assert abs(times[-1] - 0.001) < 1.0e-14
        assert np.all(np.diff(times) > 0)
        change = np.any(np.diff(force, axis=0) != 0, axis=-1)
        for who, i in np.ndindex(*change.shape[1:]):
            stops = np.r_[0.0, times[:-1][change[:, who, i]], times[-1]]
            assert np.diff(stops).min() >= h - 1.0e-14
        assert np.allclose(signals[-1].max(1), group.peak, rtol=1e-12, atol=1e-13)
        assert np.allclose(
            (np.diff(np.r_[0, times])[:, None] * (force**2).sum((2, 3))).sum(0),
            group.work,
            rtol=1e-12,
            atol=1e-13,
        )
        assert np.allclose(
            abs(est - P).max((1, 2)), group.error, rtol=1e-12, atol=1e-25
        )
        if j not in (0, 6, 12, 18, 24, 40, 73, 75, 77, 79, 81, 96):
            continue
        for a in set([int(group.peak.to_numpy().argmax()), len(group) - 1]):
            x = np.zeros(opt["N"] * 4)
            last = 0.0
            worst = 0.0
            diff = 0.0
            for k, (time, u) in enumerate(zip(times, force[:, a])):
                grid = np.linspace(last, time, 17)
                sol = solve_ivp(
                    lambda _, y: derivative(y, P[a], u),
                    (last, time),
                    x,
                    method="DOP853",
                    t_eval=grid,
                    atol=1e-22,
                    rtol=3e-13,
                )
                assert sol.success
                x = sol.y[:, -1]
                last = time
                diff = max(diff, abs(x - state[k, a].ravel()).max())
                worst = max(
                    worst,
                    np.ptp(sol.y.T.reshape(-1, opt["N"], 4)[..., 2:], axis=1).max()
                    / 1e-5,
                )
            err = abs(worst - group.peak.iloc[a])
            rows.append([j, a, diff, worst, err])
            assert err < 1.0e-9 and diff < 1.0e-13
    rows.sort()
    y = pd.DataFrame(
        rows,
        columns=[
            "job",
            "sample",
            "state_difference",
            "peak_recomputed",
            "peak_difference",
        ],
    )
    y.to_csv("results/dop853.csv", index=False)
    print("verified tapes", len(jobs), "worlds", len(df), "DOP853 replays", len(rows))
    print(y.iloc[:, [2, 4]].max())


if __name__ == "__main__":
    test_inverse()
    run()


def audit_hub():
    df = pd.read_csv("results/hub_runs.csv", float_precision="round_trip")
    for j, opt in enumerate(json.loads(Path("results/hub_jobs.json").read_text())):
        group = df[df.job == j]
        with np.load("results/traces/hub_%02d.npz" % j) as tape:
            u, y, v, t = (
                tape["commands"],
                tape["observed"],
                tape["states"][..., 2:],
                tape["times"],
            )
            assert np.array_equal(y, v + tape["errors"])
            h = group.h.iloc[0]
            b = opt["bits"]
            p = group.pilot.iloc[0]
            s = (y[0, :, 0, 0] / (h / 2)).clip(p / opt["L"] - 1, p + 1)
            target = s + (y[2, :, 0, 0] - y[1, :, 0, 0]) / (opt["gamma"] * h)
            assert np.array_equal(
                tape["packet"], np.rint(target.clip(-8, 8) * (1 << b)) / (1 << b)
            )
            assert np.allclose(
                abs(v - v[:, :, :1]).max((0, 2, 3)) / 1e-5,
                group.peak,
                atol=1e-9,
                rtol=0,
            )
            assert np.allclose(
                np.ptp(v, axis=2).max((0, 2)) / 1e-5, group.all_pairs, atol=1e-9, rtol=0
            )
            assert np.all(u[2, :, 1:] == u[1, :, 1:])
            assert np.all(u[3, :, 0] == u[2, :, 0])
            assert abs(t[-1] - 0.001) < 1e-14
            assert np.allclose(
                abs(tape["estimate"] - tape["P"]).max((1, 2)),
                group.error,
                atol=1e-25,
                rtol=1e-12,
            )
    print(
        "hub runs",
        len(df),
        "star passes",
        sum(df.motion_ok),
        "all-pairs passes",
        sum(df.pair_ok),
    )


if __name__ == "__main__":
    audit_hub()
