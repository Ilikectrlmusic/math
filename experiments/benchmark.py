"""Quadratic multinorm adaptation and comparisons at a common worst-case upper envelope."""

from experiments.network import *
from scipy.linalg import eigvalsh
import cvxpy as cp
import warnings


def path(z, r, s, g):
    # graph has s free layers and one deterministic macro-edge for r repeats
    mats = [z.A / g, z.A[:, ::-1] / g]
    lock = np.linalg.matrix_power(mats[0], r)
    edges = [(i, i + 1, m) for i in range(s) for m in mats] + [(s, 0, lock)]
    P = [cp.Variable((2, 2), symmetric=True) for _ in range(s + 1)]
    t = cp.Variable()
    prob = cp.Problem(
        cp.Maximize(t),
        [sum(cp.trace(H) for H in P) == 2 * (s + 1)]
        + [H >> t * np.eye(2) for H in P]
        + [P[i] - M.T @ P[j] @ M >> t * np.eye(2) for i, j, M in edges],
    )
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        prob.solve(solver="CLARABEL", max_iter=150)
    Q = np.stack([H.value for H in P])
    eig = min(min(np.linalg.eigvalsh(H)) for H in Q)
    slack = min(min(np.linalg.eigvalsh(Q[i] - M.T @ Q[j] @ M)) for i, j, M in edges)
    fl = max(max(eigvalsh(M.T @ Q[j] @ M, Q[i])) for i, j, M in edges) if eig > 0 else np.nan
    witness = max(abs(np.linalg.eigvals(lock @ np.linalg.matrix_power(mats[1], s))))
    return Q, dict(
        r=r,
        s=s,
        status=prob.status,
        margin=t.value,
        post_min=eig,
        residual=slack,
        max_ratio_squared=fl,
        periodic_radius=witness,
    )


def run(cfg):
    s = cfg["default_s"]
    g = cfg["g"]
    p = cfg["spectrum"][:5]
    pairs = [plant(v)[0] for v in p]
    qs = {}
    results = []
    for r in range(66, 71):
        for j, z in enumerate(pairs):
            q, res = path(z, r, s, g)
            qs[f"p{j}_r{r}"] = q
            results.append(dict(p=p[j], **res))
    df = pd.DataFrame(results)
    print(
        df.groupby("r")
        .agg(
            {
                "residual": "min",
                "periodic_radius": "max",
                "post_min": "min",
                "max_ratio_squared": "max",
            }
        )
        .to_string()
    )
    df.to_csv("results/multinorm.csv", index=False)
    np.savez_compressed("data/multinorm.npz", **qs)
    K0 = max(1.5 * z.C**2 * (2 * z.C) * (g / z.m) ** 2 * max((g / z.m) ** 2, 1.5) for z in pairs)
    R = max(z.R for z in pairs)
    # same K and consequently same geometric G for all modes, all starts
    K = K0 * (R / g) ** s
    L = K / max(z.C for z in pairs)
    print("envelope", K0, K, L, "gain", (1 / (R - 1) + K0 / (1 - g)) * R**s)
    print("dwell", ceil(max(log(z.C) / log(g / z.m) for z in pairs)))
    for name in ["seed", "validation"]:
        inputs = np.load("data/" + name + ".npz")
        y = inputs["requests"].reshape(-1, cfg["nframes"])
        out = rolling(y, pairs, g, limit=L)
        np.savez_compressed("data/" + name + "_match.npz", y=np.packbits(out, axis=1))
        X0 = np.repeat(inputs["x0"], 6, axis=0)
        rel, G, E, _ = curves(out, X0, cfg["spectrum"], pairs[2])
        r = pd.DataFrame(
            dict(
                seed=np.repeat(inputs["seeds"], 6),
                profile=cfg["profiles"] * len(inputs["seeds"]),
                policy="matched",
                edit=(out != y).mean(1),
                log10_gain=np.log10(G.max(1)),
                log10_energy=np.log10(E),
                log10_peak=np.log10(rel.max(1)),
                log10_end=np.log10(rel[:, -1]),
            )
        )
        r.to_csv("data/" + name + "_match.csv", index=False)
        d = pd.concat([pd.read_csv("data/" + name + ".csv"), r])
        print(
            name,
            r.groupby("profile")[["edit", "log10_gain", "log10_energy"]]
            .mean()
            .round(4)
            .to_string(),
        )
        tests(d, extended=True).to_csv("results/" + name + "_alltests.csv", index=False)


if __name__ == "__main__":
    run(json.loads(Path("configs/experiment.json").read_text()))
