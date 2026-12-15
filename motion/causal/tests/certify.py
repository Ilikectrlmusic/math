"""Exact and symbolic checks. Uses neither random floating tolerances nor LP."""

from pathlib import Path
from fractions import Fraction as F
from itertools import product
import sys, random
import sympy as sp
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import causal as c
from skip import Skip
from scales import value, power, gap

rng = random.Random(64031)


def identities():
    q, G = sp.symbols("q G")
    t = sp.Rational(1, 2) - G / (1 - q) - q**2 * G
    Y = 1 - q + q * t
    x = Y - G
    for expr in [x / q - G - Y, x / q - G - q * (Y + G) - (1 - q) / 2]:
        print("bridge derivative:", sp.factor(expr.diff(G)))
        for g in [sp.Rational(1, 2), value(q, 1, 2)]:
            print("substitute:", sp.factor(expr.subs(G, g)))
    A, B = sp.symbols("A B")
    E = (B + q * A * (A - B) / (1 - A)) / (1 - B)
    D = (1 - q) / (1 + q)
    g = 1 / (1 / D + E)
    v = A * g / (1 - A)
    assert sp.cancel(E * g - q * A * v - B * (g + E * g - q * v)) == 0
    print("last block identity OK")
    assert value(F(1, 4), 1, 2) == F(189, 425)
    assert value(F(1, 4), 2, 2) == F(84, 143)
    assert c.dwell(F(1, 4), 4) == F(311, 672)
    assert c.frontier([(0, F(1, 4)), (F(1, 4), F(1, 4))], F(1, 2), -F(9, 10)) == -F(
        603, 1280
    )


def check(order, u, G, fast=False):
    b, q = order[0]
    tail = order[1:]
    if fast:
        s = Skip(tail, G)
    for y in (b + u, b + u * q):
        z = c.padded(tail, G, y - G)
        if fast:
            assert s.apply(y - G) == z
        assert z <= y, (order, u, G, y, z)


def templates():
    total = 0
    for q in (
        F(1, 3),
        F(3, 10),
        F(1, 4),
        F(2, 9),
        F(7, 32),
        F(4, 19),
        F(1, 5),
        F(1, 9),
        F(1, 37),
    ):
        for N in range(3, 10):
            m = N // 2
            for j in range(1, m + 1):
                g = value(q, j, N - j)
                check([(F(i < j), q) for i in range(N)], c.block(q, j, N - j), g, True)
                if j >= 2:
                    assert c.teamscale(q, q, j, N - j) == gap(q, j, N - j)
                total += 1
            if q < F(1, 5):
                continue
            G = c.peak(q, N)
            tab = c.templates(q, N)
            for j in range(N + 1):
                b = [F(i < j) for i in range(N)]
                if N % 2:
                    b.append(b.pop(m))
                cost, u = tab[j]
                check([(v, q) for v in b], u, cost)
                assert abs(u) >= (G - F(1, 2)) / q
                if j < m:
                    assert cost <= 2 * G - (1 - q) / (1 + q)
                total += 1
            if N % 2:
                for z in product([F(0), F(1, 2)], repeat=m):
                    b = [F(1)] * m + list(z) + [F(1, 2)]
                    u = tab[-1 if m == 1 and z[0] else -2][1]
                    check([(v, q) for v in b], u, G, True)
                    total += 1
    print("template endpoint pairs checked:", total)


def skip_check():
    rows = []
    for n in range(1, 12):
        for j in range(30):
            order = [
                (
                    F(rng.randint(-12, 12), 9),
                    rng.choice([F(1, 4), F(1, 2), F(2, 3), F(1)]),
                )
                for _ in range(n)
            ]
            G = F(rng.randrange(15), 17)
            s = Skip(order, G)
            x = (
                rng.choice(s.edges)
                if j % 3 == 0 and s.edges
                else F(rng.randrange(-19, 19), 12)
            )
            y = s.apply(x)
            assert c.padded(order, G, x) == y
            assert s.calls <= 1 + 4 * n * n
            rows.append(
                [
                    n,
                    j,
                    str(x),
                    s.calls,
                    s.expanded,
                    2**n - 1,
                    len(s.edges),
                    y.numerator.bit_length(),
                    y.denominator.bit_length(),
                ]
            )
    df = pd.DataFrame(
        rows,
        columns=[
            "N",
            "sample",
            "x",
            "calls",
            "expansions",
            "naive_gates",
            "edges",
            "bits_num",
            "bits_den",
        ],
    )
    df.to_csv("results/skip.csv", index=False)
    print("full exact comparison with explicit word", len(df))
    print(df.groupby("N")[["expansions", "naive_gates", "bits_num"]].max())


def boxes():
    rows = []
    for n in range(3, 9):
        for L in (F(3), F(13, 4), F(4), F(19, 4), F(5)):
            q = 1 / L
            G = c.peak(q, n)
            u = c.pilot(q, n)
            for j in range(18):
                alpha = []
                act = []
                for i in range(n):
                    k = q + (1 - q) * F(rng.randint(0, 16), 16)
                    load = F(rng.randint(-16, 16), 16)
                    a = k * u - load
                    if j % 3 == 0:
                        f = rng.choice([0, F(1, 8), F(1, 2), F(7, 8), 1])
                        low = rng.choice([0, 1])
                        a = (u * q - 1 if low else u + 1) + (1 if low else -1) * u * (
                            1 - q
                        ) * f
                        k = q + (1 - q) * f * F(rng.randint(0, 8), 8)
                        if not low:
                            k = 1 - (k - q)
                    if j % 3 == 1:
                        a = rng.choice([u - 1, u * q + 1, (1 + q) * u / 2])
                    alpha.append(a)
                    act.append(k)
                data = [c.slope_box(q, n, a) for a in alpha]
                b = [r[0] for r in data]
                cost, ids, v = c.start(q, b)
                order = [data[i][:2] for i in ids]
                assert cost <= G
                check(order, v, G, True)
                s = Skip(order, G)
                hist = None
                out = []
                for t, i in enumerate(ids):
                    if t:
                        v = s.action(t, hist[0])
                    y = b[i] + v * act[i] / data[i][2]
                    if not data[i][1] * data[i][2] <= act[i] <= data[i][2]:
                        raise ValueError("invalid gain")
                    out.append(y)
                    hist = c.update(hist, y, G) if t else (y - G, y)
                    assert hist[0] <= hist[1]
                alt, _ = c.zero_game(q, n, alpha, act)
                g = max(out) - min(out)
                a = max(alt) - min(alt)
                assert max(g, a) <= G
                rows.append(
                    [
                        n,
                        float(L),
                        j,
                        str(tuple(map(str, alpha))),
                        str(tuple(map(str, act))),
                        str(ids),
                        float(G),
                        float(g),
                        float(a),
                    ]
                )
    pd.DataFrame(
        rows,
        columns=[
            "N",
            "L",
            "case",
            "alpha",
            "k",
            "order",
            "G",
            "sufficient",
            "exact_policy",
        ],
    ).to_csv("results/boxes.csv", index=False)
    print("closed-path exact boxes and all first-responses certified:", len(rows))


if __name__ == "__main__":
    identities()
    templates()
    skip_check()
    boxes()
