"""Scenario tree linear programs independent of the scalar recursions.
Per node, lock an impulse before choosing either endpoint of the gain.
"""

from itertools import product, permutations
from pathlib import Path
from functools import lru_cache
from fractions import Fraction as F
import sys
import numpy as np, pandas as pd
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from causal import frontier, adaptive, padded, value


def chain(order):
    if not order:
        return None
    child = chain(order[1:])
    return order[0], child, child


@lru_cache(None)
def trees(ids):
    if not ids:
        return [None]
    out = []
    for i in ids:
        sub = trees(tuple(j for j in ids if j != i))
        out.extend((i, a, b) for a, b in product(sub, repeat=2))
    return out


def lp(box, tree, history=None, star=False):
    arm = [None]
    I = []
    J = []
    V = []
    rhs = []
    node = 0

    def add(entries, limit):
        for j, v in entries:
            I.append(len(rhs))
            J.append(j)
            V.append(v)
        rhs.append(limit)

    def grow(tree, past):
        nonlocal node
        if tree is None:
            return
        i, left, right = tree
        b, q = box[i]
        node += 1
        here = node
        arm.append(i)
        for k, nexttree in [(q, left), (1.0, right)]:
            for j, a, u in past:
                if star and i != 0 and arm[j] != 0:
                    continue
                for sign in [1, -1]:
                    coeff = [(here, k * sign), (j, -u * sign)]
                    limit = (a - b) * sign
                    if history is None:
                        coeff.append((0, -1.0))
                    else:
                        limit += history[1]
                    add(coeff, limit)
            if history is not None:
                l, G = history
                add([(here, -k)], b - l)
                add([(here, k), (0, -1.0)], G - b)
            grow(nexttree, past + [(here, b, k)])

    grow(tree, [])
    A = coo_matrix((V, (I, J)), shape=(len(rhs), node + 1)).tocsr()
    lo = 0 if history is None else history[0]
    res = linprog(
        [1.0] + [0.0] * node,
        A,
        rhs,
        bounds=[(lo, None)] + [(None, None)] * node,
        method="highs",
        options={
            "primal_feasibility_tolerance": 1e-9,
            "dual_feasibility_tolerance": 1e-9,
        },
    )
    if res.status == 2 and history is not None:
        return np.inf
    assert res.success, res.message
    assert max(A @ res.x - rhs) < 1.0e-7
    return res.fun


def all_cases():
    rows = []
    for n in [3, 4]:
        forest = trees(tuple(range(n)))
        for L in [3.0, 4.0, 4.75, 5.0, 9.0]:
            q = 1 / L
            m = n // 2
            box = [(float(i < m), q) for i in range(n)]
            g = value(q, m, n - m)
            vals = [lp(box, t) for t in forest]
            orders = list(permutations(range(n)))
            fixed = [lp(box, chain(t)) for t in orders]
            assert max(abs(min(vals) - g), abs(min(fixed) - g)) < 1.0e-8, (
                n,
                L,
                g,
                min(vals),
            )
            rows.extend(
                [[n, L, "tree", repr(k), v, g, v - g] for k, v in zip(forest, vals)]
            )
            rows.extend(
                [[n, L, "fixed", repr(k), v, g, v - g] for k, v in zip(orders, fixed)]
            )
            print(
                "binary trees",
                n,
                L,
                len(vals),
                "minimum",
                min(vals),
                "fixed range",
                min(fixed),
                max(fixed),
                flush=True,
            )
    for n in [5, 6, 7]:
        for L in [3.0, 4.0, 5.0]:
            q = 1 / L
            for j in range(1, n // 2 + 1):
                box = [(float(i < j), q) for i in range(n)]
                order = tuple(range(n))
                v = lp(box, chain(order))
                g = value(q, j, n - j)
                rows.append([n, L, "block", str(j), v, g, v - g])
                assert abs(v - g) < 1.0e-7, (n, L, j, g, v)
    d = pd.DataFrame(
        rows, columns=["N", "L", "type", "choice", "lp", "formula", "slack"]
    )
    print("LP totals", d.groupby("type").slack.agg(["count", "min", "max"]))
    d.to_csv("results/orders.csv", index=False)


def histories():
    G = F(1, 2)
    a = -F(9, 10)
    seq = [(F(0), F(1, 4)), (F(1, 4), F(1, 4))]
    assert frontier(seq, G, a) == -F(603, 1280) and padded(seq, G, a) == -F(143, 320)
    rng = np.random.default_rng(37295)
    rows = []
    for n in range(1, 6):
        for i in range(72):
            b = rng.uniform(-1, 1, n)
            q = rng.uniform(0.08, 0.95, n)
            G = rng.uniform(0.25, 1.4)
            l = rng.uniform(-1.2, 0.7)
            box = list(zip(b, q))
            for adapt in range(2 if n <= 3 and i < 24 else 1):
                choices = trees(tuple(range(n))) if adapt else [chain(list(range(n)))]
                ans = min(lp(box, t, (l, G)) for t in choices)
                rec = (adaptive if adapt else frontier)(box, G, l)
                # If c-l>G there is no nonempty physical history realizing
                # such input bounds. Only test the infeasibility threshold.
                gap = abs(min(l + G, ans) - min(l + G, rec))
                assert gap < 1.0e-7, (ans, rec, box, G, l)
                rows.append(
                    [
                        n,
                        i,
                        adapt,
                        repr(b.tolist()),
                        repr(q.tolist()),
                        G,
                        l,
                        ans,
                        rec,
                        gap,
                        len(choices),
                    ]
                )
    d = pd.DataFrame(
        rows,
        columns=[
            "N",
            "case",
            "adaptive",
            "b",
            "q",
            "G",
            "left",
            "lp",
            "recursion",
            "truncated_error",
            "count",
        ],
    )
    print(
        "history tests",
        len(d),
        "feasible",
        sum(d.lp <= d.left + d.G),
        "LPs",
        d["count"].sum(),
        "max gap",
        d.truncated_error.max(),
    )
    d.to_csv("results/history.csv", index=False)


if __name__ == "__main__":
    histories()
    all_cases()
