"""Check the projection identity, all flags for short periods, and constant-sharp bounds."""

from src.restart import *
from pathlib import Path
import json, pandas as pd
from itertools import product
from src.supervisor import norm2
from experiments.network import designs
from fractions import Fraction


def brute(z, n):
    # Enumerate in lexicographic order, independently of the scalar expansion.
    X = np.eye(2)[None, :, :]
    order = np.stack([z.A / z.m, z.V])
    for _ in range(n):
        X = (order[None] @ X[:, None]).reshape(-1, 2, 2)
    N = len(X)
    bits = (np.arange(N)[:, None] >> np.arange(n - 1, -1, -1)) & 1
    scalar = np.einsum("i,nij,j->n", z.w, X, z.w)
    reward = np.einsum("ij,nji->n", z.P, X) * (z.m / z.R) ** np.sum(1 - bits, axis=1)
    logs = np.log(norm2(X))
    count = np.sum((bits[:, :-1] == 1) & (bits[:, 1:] == 0), axis=1)
    lo = z.L * (1 - z.lam) * (1 - z.tau) * count
    return bits, scalar, logs, reward, lo


def words():
    z = plant(0.445)[0]
    bits, mass, logs, t, bnd = brute(z, 16)
    assert (logs - bnd).min() > -1e-9 and t.argmax() == len(t) - 1
    np.savez_compressed("data/all16.npz", mass=mass, log=logs, dominance=t, lower=bnd)
    bits, sc, logn, t, bnd = brute(z, 12)
    w = []
    for row, actual, ln in zip(bits, sc, logn):
        ev, W = projection_moment(z, row)
        w.append((actual, ev, W, ln, ln - z.L * W))
    d = np.array(w)
    assert np.max(abs(d[:, 0] - d[:, 1])) < 1e-11 and d[:, 4].min() > -1e-10
    pd.DataFrame(d, columns=["scalar", "sum", "W", "lognorm", "slack"]).to_csv(
        "data/expansion12.csv", index_label="lex"
    )
    rng = np.random.default_rng(712823)
    rows = []
    for idx in range(128):
        u = rng.uniform(0.2, 1.5)
        t = rng.uniform(1.08, 7.0)
        a = rng.uniform(1.02, 0.99 * (1 + t + 1 / t)) * u
        b = u * t
        c = u / t
        p = Pair(a, b, c)
        flags, _, lg, reward, bnd = brute(p, 11)
        assert np.max(reward) - reward[-1] < 1e-10 and min(lg - bnd) > -1.0e-10
        rows.append(
            dict(
                id=idx,
                a=a,
                b=b,
                c=c,
                margin=p.margin,
                min_slack=min(lg - bnd),
                advantage=reward[-1] - np.max(reward[:-1]),
            )
        )
    pd.DataFrame(rows).to_csv("data/open_pairs.csv", index=False)
    p = Pair(5.0, 2.0, 0.5)
    w = brute(p, 2)[3]
    assert w[2] > w[3]
    print("outside", list(w), "expansion", np.max(abs(d[:, 0] - d[:, 1])))
    Path("results/outside.json").write_text(
        json.dumps(dict(a=5.0, b=2.0, c=0.5, values=list(w)), indent=2)
    )


def law():
    cfg = json.loads(Path("configs/experiment.json").read_text())
    band = designs()
    cert = json.loads(Path("results/certified.json").read_text())
    upperC = cert["C"][1] / cert["scale"]
    rho = log(0.98 / (cert["m"][0] / cert["scale"]))
    rows = []
    for ex in ["single", "family"]:
        p, q = (0.445, 0.445) if ex == "single" else (0.3871617405, 0.4048369494)
        z = plant(p)[0]
        burst = plant(q)[0]
        g = sqrt(z.m * z.R) if ex == "single" else 0.98
        theta = z.weight(g)
        K0 = (
            2 * z.C**3 * exp(4 * log(g / z.m)) if ex == "single" else 2 * upperC**3 * exp(4 * rho)
        )
        for s in cfg["s_grid"]:
            mean = float(oracle([z], g, s, denom=2**26)[0]) if ex == "single" else float(band[s])
            gap = cost_achieved(theta, s, mean)
            for i, sym in enumerate(["restart", "gain"]):
                eta = [log(g), 0.0][i]
                slope = log(burst.R) - eta
                fac = K0 if i == 0 else 1 / (burst.R - 1) + K0 / (1 - g)
                B = s * slope + log(fac)
                floor_gap = logcap_lower(z, burst, g, B, eta)
                const = exponent_constants(z, burst, g)[i]
                assert gap >= floor_gap - 1.0e-12
                rows.append(
                    dict(
                        example=ex,
                        budget=sym,
                        s=s,
                        theta=theta,
                        r=mean,
                        B=B,
                        lower=floor_gap,
                        upper=gap,
                        asymptotic=const,
                        scaled_lb=B * floor_gap / const,
                        scaled_ub=B * gap / const,
                    )
                )
    df = pd.DataFrame(rows)
    df.to_csv("results/laws.csv", index=False)
    print(df.query("s==16384").to_string(index=False))


def separated():
    """Two independently chosen design mistakes. Hold the service mode fixed, then the burst mode."""
    z, b = [plant(v)[0] for v in [0.3871617405, 0.4048369494]]
    g = 0.98
    rows = []
    for s in (8, 16, 32, 64, 128, 256, 512):
        for test, design in [("active_only", z), ("burst_only", b)]:
            r, _ = oracle([design], g, s, 2**26)
            theta = s / (s + float(r))
            rows.append(
                dict(
                    s=s,
                    test=test,
                    r=float(r),
                    fraction=theta,
                    burst_log_understatement=s * log(b.R / design.R),
                    necessary_rate=z.m * exp(z.h * theta),
                    target=g,
                )
            )
    pd.DataFrame(rows).to_csv("results/misspecification.csv", index=False)


if __name__ == "__main__":
    words()
    law()
    separated()
