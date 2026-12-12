"""Independent validations and extra experiments, no calls to external services."""

from fractions import Fraction as F

import math
import numpy as np
import pandas as pd
from scipy.stats import t
from .phase_graph import costs, examples
from .oracle import run, save
from .positive import cfg, plants, requests, reference, calendar, response, width


def perturb(k):
    graph = costs(examples(k))
    Q, m = graph["default"], graph["m"]
    p = max(map(len, graph["words"]))
    # The graph's analytically sufficient H can be increased when the margin is zero.
    h = graph["H"]
    if h == (m + 1) * Q:
        h += 6
    L = 2 ** (Q + 2)
    e = 120
    while True:
        eps = F(1, 2**e)
        C = (L / (1 - eps)) ** m
        delta = m * eps * C
        q = 2 * delta * (1 + C)
        E = 4 * L * delta
        if q < F(1, 2):
            U = 2 * m * E / (1 - q)
            D = 2 * E * (m + p) + U
            if D < F(1, 10**6) and 4 * (m + 1) * E + U < h - (m + 1) * Q:
                break
        e += 20
    assert E < 1 and q < 1
    return dict(
        k=k,
        m=m,
        H=h,
        Q=Q,
        phases=2 * k,
        ncl=len(graph["dest"]),
        d=2**m,
        exponent=e,
        q=float(q),
        error=float(E),
        toll_distortion=float(D),
        distortion_bound=F(math.ceil(D * 10**25), 10**25),
        pair_min=k / 6,
        all_min=1 / 6,
        pair_ratio_gt=k * (1 - 1e-6) / (1 + 1e-6),
    )


def lifted(N):
    # H U^j H=(j-N)H. Work with unscaled integer products.
    U = np.eye(3, dtype=int)
    U[0, 1] = 1
    H = np.outer([-N, 1, 0], [1, 0, 0])
    blocks = np.hstack([np.eye(3, dtype=int), U, H])
    X = np.roll(np.eye(9, dtype=int), 3, axis=0)
    Y = np.zeros_like(X)
    Y[:3] = blocks
    Z = np.zeros_like(X)
    pair = np.array([np.block([[X, Y], [Z, Z]]), np.block([[Z, Z], [Y, X]])])
    W = H.copy()
    for j in range(N + 1):
        assert np.array_equal(H @ W, (j - N) * H)
        W = U @ W
    bits = [1]
    for j in [2] + [1] * N + [2]:
        bits += [0] * j + [1]
    y = 0
    M = pair[y]
    for bit in bits:
        y ^= bit
        M = pair[y] @ M
    assert not M.any()
    return dict(N=N, minimum_original=N + 2, lifted_witness_length=len(bits) + 1)


def benchmark():
    A, d, _ = plants()
    A = A / d
    X, _ = requests()
    K, r, T = X.shape
    rows = []
    for s in cfg["widths"]:
        assert 0 < width(s) < 1
        for name, b in [
            ("balanced", reference(s, T)),
            ("ceil", np.arange(T) % (2 * s + 1) < s),
            ("equal", np.arange(T) % (2 * s) < s),
        ]:
            x, y, f = calendar(X, b)
            gain, draw, end = response(A, f.reshape(-1, T))
            edits = (x != y).mean(axis=2)
            for j, profile in enumerate(cfg["profiles"]):
                for i in range(r):
                    l = j * r + i
                    rows.append(
                        dict(
                            method=name,
                            profile=profile,
                            s=s,
                            seed_index=i,
                            edit=edits[j, i],
                            log_peak=gain[l],
                            log_draw=draw[l],
                            log_end=end[l],
                        )
                    )
    df = pd.DataFrame(rows)
    df.to_csv("data/paired.csv", index=False)
    g = df[df.method == "balanced"].drop(columns=["method"]).reset_index(drop=True)
    a = pd.read_csv("data/positive.csv")
    assert np.allclose(
        g[["edit", "log_draw", "log_peak", "log_end"]],
        a[["edit", "log_draw", "log_peak", "log_end"]],
    )
    rows = []
    for (s, profile), gr in df[df.profile.isin(["iid", "persistent", "skew"])].groupby(
        ["s", "profile"]
    ):
        for col in ["edit", "log_peak", "log_draw"]:
            x = gr.pivot(index="seed_index", columns="method", values=col)
            dif = x.balanced - x["ceil"]
            mu = dif.mean()
            h = t.ppf(0.975, r - 1) * dif.std() / np.sqrt(r)
            rows.append(
                dict(
                    s=s,
                    profile=profile,
                    measure=col,
                    balanced=x.balanced.mean(),
                    rounded=x["ceil"].mean(),
                    equal=x.equal.mean(),
                    delta=mu,
                    sd=dif.std(),
                    lower=mu - h,
                    upper=mu + h,
                )
            )
    p = pd.DataFrame(rows)
    p.to_csv("results/paired.csv", index=False)
    print(p[(p.s == 16) & (p.profile == "iid")].to_string(index=False))
    # Machine precision check independent of modal time propagation.
    import mpmath as mp

    mp.mp.dps = 80
    data = []
    for s in [2, 16, 128]:
        seq = reference(s, T)
        u = mp.matrix([1 / mp.sqrt(6)] * 6)
        Z = u.copy()
        AA = [mp.matrix(x.tolist()) for x in A]
        peak = mp.mpf(1)
        for b in seq:
            Z = AA[b] * Z + u
            peak = max(peak, mp.norm(Z))
        value = response(A, seq[None, :])[0][0]
        data.append(
            dict(
                s=s,
                fp64=value,
                mp80=mp.nstr(mp.log(peak, 2), 65),
                error=float(abs(value - mp.log(peak, 2))),
            )
        )
        assert data[-1]["error"] < 1e-11
    pd.DataFrame(data).to_csv("results/precision.csv", index=False)
    print(
        "same binary64 coefficients, high precision propagation",
        max(x["error"] for x in data),
    )


if __name__ == "__main__":
    rows = [perturb(k) for k in (1, 2, 3, 4, 5, 8)]
    pd.DataFrame(rows).to_csv("results/perturb.csv", index=False)
    print(pd.DataFrame(rows).drop(columns=["distortion_bound"]).to_string(index=False))
    pd.DataFrame([lifted(i) for i in (1, 2, 5, 10, 25, 50, 100)]).to_csv(
        "results/lift.csv", index=False
    )
    benchmark()
    more = []
    for k in (1, 3, 4, 5):
        more += run([128, 256, 512, 1024, 2048], set(), family=k)
    save(more, "results/extra.csv")
