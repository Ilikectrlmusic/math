"""Paired simulations. Nominal held dynamics are evaluated in exact modal flow."""

from src.supervisor import *
from src.previous import credit_guard
import pandas as pd
import json
from scipy.stats import binomtest
from scipy.integrate import solve_ivp


def designs():
    return {int(r.s): F(r.r) for r in pd.read_csv("results/band_design.csv").itertuples()}


F = Fraction


def case(seed, cfg):
    p = np.asarray(cfg["spectrum"])
    T = cfg["nframes"]
    rng = np.random.default_rng(seed)
    coin = rng.random((6, T))
    a = np.arange(T) % 2
    z = np.bitwise_xor.accumulate((coin[1] < 0.10).astype(np.int8)) ^ int(coin[5, 0] < 0.5)
    bits = np.array(
        [
            coin[0] < 0.5,
            z,
            a,
            np.where((np.arange(T) // 32) % 2, coin[3] < 0.5, a),
            coin[4] < 0.9,
            np.ones(T),
        ],
        dtype=np.int8,
    )
    n = len(p) + 1
    U = np.zeros((n, n - 1))
    for j in range(1, n):
        U[:j, j - 1] = 1
        U[j, j - 1] = -j
        U[:, j - 1] /= sqrt(j * (j + 1))
    U = U[rng.permutation(n)]
    L = (U * p) @ U.T
    assert np.max(L - np.diag(L.diagonal())) <= 1e-12
    x0 = U.T @ rng.normal(size=(n, 2))
    return bits, U, L, x0, rng.integers(0, 1 << 16)


def dwell(x, d):
    y = x.copy()
    for w in y:
        age = d
        last = 0
        for j, bit in enumerate(w):
            if last != bit and age >= d:
                last = int(bit)
                age = 0
            age += 1
            w[j] = last
    return y


def trace(x, pairs, g, keys, s, mean, ablate=True, limit=1.5, legacy=False):
    mats = np.stack([[z.A, z.A.T] for z in pairs], axis=1) / g
    P = np.stack([[z.P, z.P.T] for z in pairs], axis=1)
    C = np.array([z.C for z in pairs])
    setup = (mats, P, C)
    d = ceil(max(log(z.C) / log(g / z.m) for z in pairs))
    policies = {
        "direct": x,
        "lock": np.zeros_like(x),
        "dwell": dwell(x, d),
        "prefix": prefix(x, pairs, g),
    }
    policies["previous"] = np.array(
        [credit_guard(r, setup, 0.10649, u, relax=True) for r, u in zip(x, keys)]
    )
    policies["rolling"] = rolling(x, pairs, g, limit=limit)
    for k in ("last", "vote"):
        policies[k] = np.array([calendar(w, s, mean, k) for w in x])
    for j, name in enumerate(["greedy", "no_internal", "no_whole", "no_suffix"]):
        if j and not ablate:
            break
        policies[name] = schedule_many(x, pairs, g, s, mean, j + 10 * legacy, limit=limit)
    return policies


def energy_mats(p):
    out = []
    for v in p:
        item = []
        for gaps in [[2, 8, 8, 2], [8, 2, 2, 8]]:
            M = np.eye(2)
            Q = np.zeros((2, 2))
            for h in gaps:
                Q += h * v**2 * np.outer(M[0], M[0])
                M = hold(h, v) @ M
            item.append(Q)
        out.append(item)
    return np.stack(out, 1)


def curves(y, x0, p, burst):
    # y is (trajectory, frame), harmonics are (trajectory, mode, coordinate)
    n, T = y.shape
    A = np.stack([frames(v) for v in p], axis=1)
    Q = energy_mats(p)
    AB = np.stack([burst.A, burst.A.T])
    dist = np.empty((n, T + 1))
    gain = np.empty_like(dist)
    X = x0.copy()
    E = np.zeros(n)
    vector = np.full((n, 2), 1 / sqrt(2))
    gain[:, 0] = 1.0
    dist[:, 0] = np.linalg.norm(X, axis=(-1, -2))
    samples = [X.copy()]
    for j in range(T):
        a = y[:, j]
        E += np.einsum("nki,nkij,nkj->n", X, Q[a], X) / 8
        X = (A[a] @ X[..., None])[..., 0]
        dist[:, j + 1] = np.linalg.norm(X, axis=(-1, -2))
        vector = (AB[a] @ vector[..., None])[..., 0] + 1 / sqrt(2)
        gain[:, j + 1] = np.linalg.norm(vector, axis=1)
        if (j + 1) % 128 == 0:
            samples.append(X.copy())
    rel = dist / dist[:, 0, None]
    assert np.isfinite(E).all() and np.isfinite(gain).all() and np.isfinite(rel).all()
    return rel, gain, E, np.stack(samples, axis=1)


def solve_direct(U, L, X0, y, p):
    X = U @ X0
    Z = X0.copy()
    err = []
    for bit in y:
        for h in ((2, 8, 8, 2), (8, 2, 2, 8))[bit]:
            force = -L @ X[:, 0]

            def dyn(t, x):
                V = x[1::2]
                return np.stack([V, force - V], axis=1).ravel()

            sol = solve_ivp(dyn, (0, h), X.ravel(), method="DOP853", atol=2.0e-14, rtol=1.0e-12)
            assert sol.success
            X = sol.y[:, -1].reshape(-1, 2)
            Z = np.stack([hold(h, v) @ z for v, z in zip(p, Z)])
        err.append(np.linalg.norm(U.T @ X - Z) / np.linalg.norm(Z))
    return max(err)


def tests(df, extended=False):
    rows = []
    rng = np.random.default_rng(1121)
    for profile in ["iid", "persistent", "bursts", "skew"]:
        for metric in ["edit", "log10_gain", "log10_energy"]:
            tab = df[df.profile == profile].pivot(index="seed", columns="policy", values=metric)
            for k in ["prefix", "previous", "rolling", "last", "dwell"] + (
                ["matched"] if extended else []
            ):
                diff = (tab.greedy - tab[k]).to_numpy()
                b = diff[rng.integers(0, len(diff), (5000, len(diff)))].mean(axis=1)
                low, high = np.quantile(b, [0.025, 0.975])
                wins = (diff < 0).sum()
                losses = (diff > 0).sum()
                p = binomtest(wins, wins + losses).pvalue if wins + losses else 1.0
                rows.append(
                    dict(
                        profile=profile,
                        metric=metric,
                        k=k,
                        mean=diff.mean(),
                        sd=diff.std(ddof=1),
                        lo=low,
                        hi=high,
                        wins=wins,
                        losses=losses,
                        p=p,
                    )
                )
    r = pd.DataFrame(rows)
    ids = np.argsort(r.p.to_numpy())
    r.loc[ids, "holm"] = np.minimum(
        1, np.maximum.accumulate((len(ids) - np.arange(len(ids))) * r.p.to_numpy()[ids])
    )
    return r


def run(label, cfg, limit=1.5, dest="", legacy=False):
    for k in ["data", "results"]:
        Path(dest + k).mkdir(parents=True, exist_ok=True)
    T = cfg["nframes"]
    g = cfg["g"]
    p = cfg["spectrum"]
    start = cfg[label + "_start"]
    seeds = start + np.arange(cfg["seed_count"])
    w, U, L, X0, key = map(np.stack, zip(*(case(k, cfg) for k in seeds)))
    n = cfg["seed_count"]
    h = len(cfg["profiles"])
    x = w.reshape(-1, T)
    pairs = [plant(v)[0] for v in p[:5]]
    s = cfg["default_s"]
    mean = designs()[s]
    out = trace(x, pairs, g, np.repeat(key, h), s, mean, limit=limit, legacy=legacy)
    assert list(out) == cfg["calendars"]
    A = np.repeat(X0, h, axis=0)
    rows = []
    archive = {}
    audits = []
    print(label, [(k, round((w != x).mean(), 4)) for k, w in out.items()], flush=True)
    for name, y in out.items():
        rel, G, E, sample = curves(y, A, p, pairs[2])
        archive[name + "_phase"] = np.packbits(y, axis=1)
        archive[name + "_response"] = np.stack([rel[:, ::32], G[:, ::32]], axis=2)
        archive[name + "_states"] = sample[:6]
        for j, seed in enumerate(seeds):
            for k, profile in enumerate(cfg["profiles"]):
                i = j * h + k
                rows.append(
                    dict(
                        seed=seed,
                        profile=profile,
                        policy=name,
                        edit=np.mean(x[i] != y[i]),
                        log10_end=np.log10(rel[i, -1]),
                        log10_peak=np.log10(rel[i].max()),
                        log10_gain=np.log10(G[i].max()),
                        log10_energy=np.log10(E[i]),
                    )
                )
        if name in ("greedy", "no_internal", "no_whole", "no_suffix", "last", "vote"):
            # All complete blocks in first four seeds. Independent scan uses unreduced subwindows.
            v = validate(
                x[: 4 * h],
                y[: 4 * h],
                pairs,
                g,
                s,
                mean,
                vote=name == "vote",
                limit=limit,
                legacy=legacy,
            )
            print("check", name, v, flush=True)
            audits.append(dict(policy=name, internal=v[0], whole=v[1], suffix=v[2]))
            if name in ("greedy", "last", "vote"):
                assert np.max(v) <= 1 + 1e-9
    np.savez_compressed(
        dest + "data/" + label + ".npz",
        requests=w,
        seeds=seeds,
        U=U,
        L=L,
        x0=X0,
        keys=key,
        **archive,
    )
    df = pd.DataFrame(rows)
    df.to_csv(dest + "data/" + label + ".csv", index=False)
    tests(df).to_csv(dest + "results/" + label + "_paired.csv", index=False)
    stats = df.groupby(["profile", "policy"])[
        ["edit", "log10_gain", "log10_end", "log10_energy", "log10_peak"]
    ].agg(["mean", "std"])
    stats.columns = ["_".join(z) for z in stats.columns]
    stats.to_csv(dest + "results/" + label + "_stats.csv")
    result = []
    for j, k in enumerate(["greedy", "vote", "rolling", "prefix", "direct", "previous"]):
        e = solve_direct(U[j], L[j], X0[j], out[k][j * h + j, :32], p)
        result.append(dict(seed=seeds[j], policy=k, frames=32, relative_max=e))
    pd.DataFrame(audits).to_csv(dest + "results/" + label + "_guard.csv", index=False)
    pd.DataFrame(result).to_csv(dest + "results/" + label + "_ode.csv", index=False)
    assert max(a["relative_max"] for a in result) < 1e-9
    print(label, len(df), "max error", max(a["relative_max"] for a in result), flush=True)


if __name__ == "__main__":
    cfg = json.loads(Path("configs/experiment.json").read_text())
    import sys

    old = "--v1" in sys.argv
    v2 = "--v2" in sys.argv
    for k in ("seed", "validation"):
        run(
            k,
            cfg,
            1.0 if old else 1.5,
            "archive/v1/" if old else ("archive/v2/" if v2 else ""),
            old or v2,
        )
