"""Off-grid and corner tests. Exhaustive only over the explicitly tabulated subsets."""

from pathlib import Path
from fractions import Fraction as F
import sys, random
from itertools import product, permutations
import pandas as pd
import networkx as nx

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from policy import *
from eliminate import feasible


def at(q, u, z, code, gain, short=False):
    P = u * (1 + q) / 2
    a = (
        P + code * (1 - z)
        if abs(code) <= 1
        else P + (1 if code > 0 else -1) * (1 - z + 2 * z * (abs(code) - 1))
    )
    b, p, r, unit = box(q, u, z, a, short)
    return (b, p), p + gain * (1 - p)


def p3():
    rows = []
    for q in (F(1, 5), F(21, 100), F(23, 100), F(59, 250), F(6, 25), F(1, 4), F(1, 3)):
        H, u, z = setup(q, 2, 3)
        G = max(F(1, 2), base(q) ** 2 / (q + base(q)))
        peak = 0
        binary = [(1, q), (1, q), (0, q)]
        assert not any(
            feasible(
                [(0, 1), (1, 2)],
                binary,
                o,
                base(q) ** 2 / (q + base(q)) - F(1, 10**12),
                F(1),
            )
            for o in permutations(range(3))
        )
        cnt = 0
        for code in product(
            [F(i, 2) for i in range(-4, 5)] + [F(1001, 1000), F(-1001, 1000)], repeat=3
        ):
            pairs = [at(q, u, z, c, 0, True)[0] for c in code]
            for mask in product([0, 1], repeat=3):
                s = short_actions(q, pairs)
                x = {}
                try:
                    layer = next(s)
                    while True:
                        for i, d in layer.items():
                            b, p = pairs[i]
                            x[i] = b + (p if mask[i] else F(1)) * d
                        layer = s.send(x)
                except StopIteration:
                    pass
                peak = max(peak, abs(x[0] - x[1]), abs(x[1] - x[2]))
                cnt += 1
                assert peak <= G, (q, code, mask, peak, G, x)
        rows.append((str(q), str(G), str(peak), cnt))
        print("P3", rows[-1], flush=True)
    pd.DataFrame(rows, columns=["q", "guarantee", "peak", "checked"]).to_csv(
        "results/short.csv", index=False
    )


def many():
    rng = random.Random(370114)
    sample = lambda: F(rng.randint(0, 10000), 10000)

    def choose():
        return rng.choice([F(0), F(1), sample()])

    rows = []
    for n in range(4, 12):
        for index, tree in enumerate(nx.nonisomorphic_trees(n)):
            plan = pack(tree)
            k = plan[0]
            peak = 0
            count = 0
            for trial in range(16):
                q = F(1, rng.choice([3, 4, 5])) if trial < 8 else 1 / (3 + sample() * 2)
                H, u, z = setup(q, k, n)
                cells = [
                    at(
                        q,
                        u,
                        z,
                        rng.choice([1, -1]) * (rng.choice([1 + choose(), sample()])),
                        choose(),
                    )
                    for i in range(n)
                ]
                b, g = zip(*cells)
                x = {}
                for stage, layer in enumerate(plan[3]):
                    for i in layer:
                        v = launch(plan, stage, i, q, b, x)
                        x[i] = b[i][0] + g[i] * v
                score = max(abs(x[i] - x[j]) for i, j in tree.edges) / (
                    1 - tree_loss(q, k)
                )
                assert score <= 1, (n, index, trial, score)
                peak = max(peak, score)
                count += 1
            rows.append((n, index, k, str(sorted(tree.edges)), count, str(peak)))
        print("trees", n, len(rows), flush=True)
    pd.DataFrame(
        rows, columns=["n", "index", "diam", "edges", "checked", "max_score"]
    ).to_csv("results/trees.csv", index=False)


def forest():
    r = random.Random(30312)
    rows = []
    for L in (4, 5, 10, 26, 65):
        q = F(1, L)
        D = base(q)
        if L <= 5:
            S = 8 * (L - 1) / F(3 * L - 1)
        else:
            a = round((L - 1) ** 0.5)
            assert a * a == L - 1
            S = 1 / (F(1, 2) - (1 - F(1, a)) ** 2 / 4)
        Z = S / 2 - 1
        B = F(1) if L <= 5 else F(1, a - 1)
        rate = 1 / (1 + (L - 1) * B)
        assert 4 * (1 - B * Z) == S * (1 / (1 - q) + rate / (1 - rate))
        for d in range(2, 6):
            s = F(1, sum(L**i for i in range(2 ** (d - 1))))
            theta = min(1, s * S / (2 * Z + (1 - s) * (4 * D - S)))
            W = (1 - theta) * S + 4 * D * theta
            c = (1 - theta) * (1 - Z) * (2 - 1 / D)
            z = (1 - theta) * Z
            u = 2 * z / (1 - q)
            assert (1 - s) * W <= 2 * (1 + z) < S
            peak = 0
            for _ in range(128):
                ys = []
                for j in range(d):
                    code = r.choice([F(1), B - 2, F(r.randrange(-200, 201), 100)])
                    alpha = z / D + (
                        code * (1 - z)
                        if abs(code) <= 1
                        else (1 if code > 0 else -1) * (1 - z + 2 * z * (abs(code) - 1))
                    )
                    _, p, _, _ = box(q, u, z, alpha)
                    b = F(1, 2) + (2 * alpha - c) / W
                    assert h(b, p, 0) <= 1
                    action = depth_policy(q, d, ys, b, p)
                    ys.append(b + r.choice([p, 1, (p + 1) / 2]) * action)
                peak = max(peak, max(ys) - min(ys))
                assert peak <= 1 - s
            rows.append((L, d, str(s), str(peak), str(1 / (2 + 2 * z))))
    pd.DataFrame(rows, columns=["L", "depth", "s", "max_diameter", "H_lower"]).to_csv(
        "results/closure.csv", index=False
    )


if __name__ == "__main__":
    p3()
    many()
    forest()
