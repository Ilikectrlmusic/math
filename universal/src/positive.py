"""Full-rank positive six-dimensional disagreement dynamics, using binary logarithms."""

import numpy as np
from fractions import Fraction as F
import math, json
from pathlib import Path
import pandas as pd
import scipy.linalg as la

cfg = json.loads(Path("config.json").read_text())
n = cfg["n"]
z = float(F(cfg["zeta"]))
m, R = map(float, [F(cfg["m"]), cfg["R"]])
g = math.sqrt(m * R)
a = 1.5


def plants():
    assert (n, z, m, R) == (6, 0.05, 0.25, 2.0)
    # T matrices are convex combinations of permutation matrices.
    I = np.eye(n, dtype=np.int64)
    U = np.ones((n, n), dtype=np.int64)
    ps = [
        [1, 2, 3, 4, 5, 0],
        [1, 0, 3, 4, 5, 2],
        [2, 0, 3, 1, 5, 4],
        [1, 3, 2, 5, 0, 4],
    ]
    T = np.array([3 * I[ps[0]] + I[ps[1]], 3 * I[ps[2]] + I[ps[3]]])
    P = 19 * 4 * U[None] + n * T  # common denominator 20*4*n
    E = np.array([[2] * n, [4, 1, 4, 1, 4, 1]], dtype=np.int64)
    # A_i = rho_i diag(E_i)^(-1) S_i diag(E_i).
    A = P * E[:, None, :] * (4 // E[:, :, None]) * np.array([1, 8])[:, None, None]
    denom = 20 * 4 * n * 16
    assert (A[1] > A[0]).all()
    for i, rho in enumerate([1, 8]):
        assert np.array_equal(E[i] @ A[i] * 4, E[i] * denom * rho)
        assert (E[1 - i] @ A[i] > E[i] @ A[i]).all()
    return A, denom, E


def algebra(A, p=1009):
    """Exact modular independence of the word span. Keep 36 independent words."""
    basis = {}
    todo = [(np.eye(n, dtype=np.int64), "")]
    words = []
    while todo:
        t, w = todo.pop(0)
        v = t.ravel()
        for k in sorted(basis):
            v = (v - v[k] * basis[k]) % p
        if np.any(v):
            k = int(np.flatnonzero(v)[0])
            basis[k] = v * pow(int(v[k]), -1, p) % p
            words.append(w)
            for i in (0, 1):
                todo.append(((A[i] @ t) % p, w + str(i)))
    return words


def detint(A):
    # Fraction-free Bareiss elimination with row pivoting.
    z = A.astype(object)
    den = 1
    sign = 1
    for i in range(len(z) - 1):
        pivot = next(k for k in range(i, len(z)) if z[k, i] != 0)
        if pivot != i:
            z[[i, pivot]] = z[[pivot, i]]
            sign *= -1
        for j in range(i + 1, len(z)):
            z[j, i + 1 :] = (z[i, i] * z[j, i + 1 :] - z[j, i] * z[i, i + 1 :]) // den
        den = z[i, i]
    return int(sign * z[-1, -1])


def width(s):
    # The upward grid is excess length per cycle, not a varying execution count.
    extra = 2 * math.log2(1.25 + 0.75 * z**s) / a
    num = math.ceil(extra * 10**9) + 1

    # Exact, directed rational logs via inverse tanh with tail bound.
    def series(x):
        y = (x - 1) / (x + 1)
        partial = sum(
            (2 * y ** (2 * k + 1) / (2 * k + 1) for k in range(18)), start=F(0)
        )
        return partial, partial + 2 * y**37 / (37 * (1 - y * y))

    cap = F(5, 4) + F(3, 4) * F(1, 20) ** min(s, 15)
    q = series(cap)[1] / series(F(2))[0] * F(4, 3)
    assert q < F(num, 10**9)
    return F(num, 10**9)


def reference(s, T):
    extra = width(s)
    j = t = 0
    flags = np.zeros(T, dtype=np.int8)
    while t < T:
        r = s + int((j + 1) * extra) - int(j * extra)
        flags[t : t + s] = 1
        t += s + r
        j += 1
    return flags


def proof_data():
    A, d, E = plants()
    ws = algebra(A)
    assert len(ws) == n * n, len(ws)
    record = dict(
        A=A.tolist(),
        denominator=d,
        E=E.tolist(),
        field=1009,
        word_basis=ws,
        det_integer=[detint(x) for x in A],
        column_margins=[int(min((E[1 - i] - E[i]) @ A[i])) for i in [0, 1]],
    )
    assert all(record["det_integer"])
    print(
        "span",
        len(ws),
        "det numerators",
        record["det_integer"],
        "column margins",
        record["column_margins"],
    )
    Path("results/algebra.json").write_text(json.dumps(record, indent=2))
    rows = []
    for s in cfg["long_widths"]:
        q = width(s)
        c = F(s + q, 2 * s + q)
        Kbits = a * s + 10
        # Floored lower view from the all-change run in a lag-witness block
        rows.append(
            dict(
                s=s,
                extra=str(q),
                edit=str(c),
                log2K_upper=Kbits,
                log2K_lower=a * s,
                scaled=(float(c) - 0.5) * Kbits,
                limit=math.log2(1.25) / 2,
            )
        )
    pd.DataFrame(rows).to_csv("results/positive_bounds.csv", index=False)


def requests():
    rng = np.random.default_rng(cfg["seed"])
    M, T = cfg["replications"], cfg["T"]
    u = rng.random((3, M, T))
    X = np.stack(
        [
            (u[0] < 0.5),
            np.bitwise_xor.accumulate((u[1] < 0.1).astype(np.int8), axis=1),
            u[2] < 0.9,
            np.tile(np.arange(T) % 2, (M, 1)),
            np.zeros((M, T)),
        ],
        axis=0,
    ).astype(np.int8)
    return X, rng.standard_normal((M, cfg["agents"], n))


def calendar(X, b):
    k, r, T = X.shape
    y = np.zeros((k, r, T), np.int8)
    f = np.empty_like(y)
    x = X.copy()
    for i in range(T):
        last = y[:, :, i - 1]
        x[-1, :, i] = 1 - last[-1]
        y[:, :, i] = x[:, :, i] if b[i] else last
        f[:, :, i] = y[:, :, i] != last
    assert (f <= b).all() and np.array_equal(f[-1, 0], b)
    return x, y, f


def response(A, flags):
    # Positive forcing, phase-independent vector. No subtraction between large numbers.
    m, T = flags.shape
    u = np.ones(n) / math.sqrt(n)
    Z = np.tile(u, (m, 1))
    gain = np.ones(m)
    # Log-normalized product and exact Lindley recursion for a comparison witness
    Y = Z.copy()
    logp = np.zeros(m)
    minp = np.zeros(m)
    draw = np.zeros(m)
    for t in range(T):
        step = A[flags[:, t]]
        Z = (step @ Z[..., None])[..., 0] + u
        gain = np.maximum(gain, np.linalg.norm(Z, axis=1))
        Y = (step @ Y[..., None])[..., 0]
        size = np.linalg.norm(Y, axis=1)
        Y /= size[:, None]
        logp += np.log2(size / g)
        draw = np.maximum(draw, logp - minp)
        minp = np.minimum(minp, logp)
    return np.log2(gain), draw, logp + T * np.log2(g)


def nodes(A, U, flags):
    # Direct synchronous node integration versus projected modal coordinates.
    # Recenter every step and scale both sides to avoid losing the disagreement to rounding.
    N = cfg["agents"]
    V = la.helmert(N).T
    avg = np.ones((N, N)) / N
    worst = []
    for j, row in enumerate(flags):
        X = U[j]
        X = X - X.mean(0)
        Z = V.T @ X
        mx = 0
        for bit in row[:300]:
            W = avg @ X
            X = X + (W - X) @ (np.eye(n) - A[bit]).T
            Z = Z @ A[bit].T
            y = np.linalg.norm(Z)
            Z /= y
            X = (X - X.mean(0)) / y
            mx = max(mx, np.linalg.norm(X - V @ Z))
        worst.append(mx)
    assert max(worst) < 1e-10
    return max(worst)


def enumerate_short(A):
    # Exhaust all 3^10 ordered binary pairs using one pass and storage of 2^10 products.
    X = np.eye(n)[None]
    for _ in range(10):
        X = (A[None] @ X[:, None]).reshape(-1, n, n)
    norms = np.linalg.norm(X, 2, axis=(1, 2))
    ks = np.arange(len(X))
    u, v = np.where((ks[:, None] & ks[None, :]) == ks[:, None])
    assert len(u) == 3**10
    assert (norms[u] <= norms[v] + 1.0e-13).all()
    print(
        "ordered pairs", len(u), "min ratio", min(norms[v[u != v]] / norms[u[u != v]])
    )
    return norms


def run():
    proof_data()
    A, d, E = plants()
    A = A / d
    norm = enumerate_short(A)
    X, initial = requests()
    k, r, T = X.shape
    archive = dict(x=X, initial=initial, exhaustive=norm)
    rows = []
    for s in cfg["widths"]:
        b = reference(s, T)
        x, y, f = calendar(X, b)
        archive[f"b{s}"] = b
        archive[f"phase{s}"] = np.packbits(y, axis=-1)
        gain, draw, end = response(A, f.reshape(-1, T))
        archive[f"measures{s}"] = np.stack([gain, draw, end])
        err = nodes(A, initial, f[0])
        edits = (x != y).mean(axis=2)
        for j, profile in enumerate(cfg["profiles"]):
            for i in range(r):
                h = j * r + i
                rows.append(
                    dict(
                        profile=profile,
                        s=s,
                        seed_index=i,
                        edit=edits[j, i],
                        log_peak=gain[h],
                        log_draw=draw[h],
                        log_end=end[h],
                    )
                )
        print("width", s, "iid edit", round(edits[0].mean(), 5), "max node error", err)
        assert draw.max() <= a * s + 10
    df = pd.DataFrame(rows)
    df.to_csv("data/positive.csv", index=False)
    np.savez_compressed("data/positive.npz", **archive)
    stats = df.groupby(["profile", "s"])[
        ["edit", "log_peak", "log_draw", "log_end"]
    ].agg(["mean", "std"])
    stats.columns = ["_".join(v) for v in stats.columns]
    stats.to_csv("results/positive.csv")


if __name__ == "__main__":
    run()
