"""Finite obstruction certificates for D7. Exact Fraction computation on
small paths. No enumeration of controllers, no assumption of a fixed ordering.
"""

from fractions import Fraction as F
from itertools import product
import pandas as pd
import random


def compose(lines, x=None):
    if x is None:
        a, b = F(1), F(0)
        for m, c in lines:
            a, b = m * a, m * b + c
        return a, b
    for m, c in lines:
        x = m * x + c
    return x


def bound(word, first, last, lower):
    # Later endpoint lower bound or earlier endpoint upper bound from
    # the round trip of a pair of simultaneously determined responses.
    fwd = word[first:last]
    rev = word[first + 1 : last + 1][::-1]
    a, b = compose(rev + fwd if lower else fwd + rev)
    assert a < 1 if lower else a > 1
    return b / (1 - a)


def obstruct(plus, minus, start, end, word, u, block):
    pivots = [start, start + block + u, end - 2 * block - u, end - block]
    for s in range(start + block, pivots[1]):
        word[s] = plus[s]
    for s in range(pivots[2] + block, pivots[3]):
        word[s] = minus[s]
    # On the two outer pairs and each choice of anchors derive independent
    # bounds at the left and right of the unassigned segment.
    i = pivots[1] + block
    j = pivots[2]
    left = []
    right = []
    for a, b in product(range(block), repeat=2):
        x, y = pivots[0] + a, pivots[1] + b
        low = bound(word, x, y, True)
        left.append(compose(word[y:i], low))
        x, y = pivots[2] + a, pivots[3] + b
        upper = bound(word, x, y, False)
        A, B = compose(word[j:x])
        right.append((upper - B) / A)
    at = min(left)
    for c in range(i, j):
        word[c] = max((plus[c], minus[c]), key=lambda z: z[0] * at + z[1])
        at = compose([word[c]], at)
    assert at > max(right)
    return at - max(right)


def build(L, scale, seed):
    rng = random.Random(seed)
    q = F(1, L)
    D = (1 - q) / (1 + q)
    x = round((L - 1) ** 0.5)
    assert x * x == L - 1
    B = 1 / F(x - 1)
    r = 1 / (1 + (L - 1) * B)
    S = 1 / (F(1, 2) - (1 - F(1, x)) ** 2 / 4)
    Z = S / 2 - 1
    G = S - 2 * scale
    b, u, v = 8, 45, 48
    n = 4 * b + 2 * u + v
    distances = [F(rng.randint(20, 60), 10) * scale for i in range(n)]
    z = [Z - d for d in distances]
    assert min(z) > 0 and all(a + c + abs(a - c) / D <= G - 2 for a, c in zip(z, z[1:]))
    plus = []
    minus = []
    for a, d in zip(z, distances):
        bh = 2 * (a / D + 1 - a)
        bl = 2 * (a / D - 1 - a * (1 - 2 * B))
        H = bh - G / (1 - q)
        K = bl + r * G / (1 - r)
        assert H - K == 4 * B * d + (S - G) * (1 / (1 - q) + r / (1 - r))
        plus.append((q, (1 - q) * bh - G))
        minus.append((1 / r, (1 - 1 / r) * bl - G))
    word = [None] * n
    checks = []
    for s in (0, b + u, n - 2 * b - u, n - b):
        for a in (s, s + b - 1):
            word[a] = plus[a]
        word[s + 2] = plus[s + 2]
        word[s + b - 3] = minus[s + b - 3]
        checks.append(obstruct(plus, minus, s, s + b, word, 1, 1))
    checks.append(obstruct(plus, minus, 0, n, word, u, b))
    assert None not in word
    seq = "".join("H" if w == plus[i] else "L" for i, w in enumerate(word))
    return [
        L,
        str(scale),
        seed,
        n,
        len(set(z)),
        str(max(distances) / min(distances)),
        b**4,
        seq,
        str(min(checks)),
    ]


if __name__ == "__main__":
    rows = []
    for L, t, seed in product([5, 10, 26, 65], [5, 25, 80], [3704, 3705, 3706]):
        rows.append(build(L, F(1, 10**t), seed))
    pd.DataFrame(
        rows,
        columns=[
            "L",
            "half_gap",
            "seed",
            "n",
            "amplitudes",
            "kappa",
            "anchor_quadruples",
            "word",
            "smallest_strict_gap",
        ],
    ).to_csv("results/pilots.csv", index=False)
    print("two-batch obstructions", len(rows), "size", rows[0][3])
