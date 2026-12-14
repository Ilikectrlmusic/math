"""Adaptive decision tree LP on a genuine star; branch order is unrestricted."""

import itertools, random
from fractions import Fraction as F
from corners import lp, trees, chain, pd
from hub import setup, family


def compare():
    rows = []
    for n in [3, 4]:
        forest = trees(tuple(range(n)))
        for L in (3.0, 4.0, 4.25, 5.0, 6.4, 9.0, 15.0):
            q = 1 / L
            G = (1 - q) / (1 + q) ** 2
            box = [(1.0, q), (1.0, q)] + [(0.0, q)] * (n - 2)
            vals = [lp(box, tree, star=True) for tree in forest]
            fixed = lp(box, chain(range(n)), star=True)
            print(
                "tree",
                n,
                L,
                "count",
                len(vals),
                "adaptive",
                min(vals),
                "center",
                fixed,
                "delta",
                min(vals) - G,
                flush=True,
            )
            if n == 4:
                assert abs(min(vals) - G) < 1e-8
            assert abs(fixed - G) < 1e-8
            rows.extend([[n, L, str(tree), v, G] for tree, v in zip(forest, vals)])
    pd.DataFrame(rows, columns=["N", "L", "tree", "lp", "center"]).to_csv(
        "results/hub_tree.csv", index=False
    )


def boxes():
    rows = []
    for L in map(
        F,
        [
            "3",
            "3.5",
            "4",
            "4.2",
            "4.24",
            "4.5",
            "5",
            "6",
            "6.46",
            "6.47",
            "7",
            "8",
            "9",
        ],
    ):
        q = 1 / L
        G, p = setup(q)
        points = set()
        for j in range(17):
            f = F(j, 16)
            for a in (
                p * q - 1 + p * (1 - q) * f,
                p + 1 - p * (1 - q) * f,
                p - 1 + f * (2 - p * (1 - q)),
            ):
                points.add(a)
        lam = G - F(1, 2)
        D = (1 - q) / (1 + q)
        if lam > (1 - D) / 2:
            # A uniform grid misses the newly active outer face near the transition.
            tipping = (lam - (1 - D) / 2) / (2 * lam)
            points.add(p * q - 1 + p * (1 - q) * (1 - tipping))
        bands = [(a, *family(q, p, a)) for a in sorted(points)]
        peak = F(0)
        off = 0
        for a, l, u in bands:
            w = 2 * ((1 + q) * p - 2 * a) / (l + u)
            for k in (l, u):
                target = 2 * a + k * w
                for b, v, r in bands:
                    dose = 2 * (target - 2 * b) / (v + r)
                    d = max(abs(target - 2 * b - s * dose) for s in [v, r])
                    if d > peak:
                        peak = d
                        worst = tuple(map(str, (a, k, b, v, r)))
                    off += int(d > 2 + (1 - q) * p)
        loss = peak - (2 + (1 - q) * p)
        rows.append([float(L), len(bands), float(G), float(loss), off, str(worst)])
        if L <= F("6.46"):
            assert loss <= 0
        if L >= F("6.47"):
            assert loss > 0
    df = pd.DataFrame(
        rows, columns=["L", "bands", "G", "excess", "failures", "maximizer"]
    )
    df.to_csv("results/hub_box.csv", index=False)
    print(df.drop(columns="maximizer").to_string(index=False))


if __name__ == "__main__":
    boxes()
    compare()
