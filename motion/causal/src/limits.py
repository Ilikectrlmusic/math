"""Subtraction-free communication gains, and rational root enclosures."""

from fractions import Fraction as F
from mpmath import mp
import pandas as pd
from causal import dwell, teamscale
from scales import value, power, gap

mp.dps = 142


def boundary(N):
    m = N // 2
    n = N - m

    def test(x):
        q = 1 / (3 + x)
        if m == 1:
            return 2 * value(q, m, n) - 1
        return x - (2 + x) * gap(q, m, n)

    lo = mp.mpf(0)
    hi = mp.mpf(2)
    for _ in range(360):
        mid = (lo + hi) / 2
        if test(mid) > 0:
            hi = mid
        else:
            lo = mid
    digits = int(-mp.floor(mp.log10(mid))) + 22
    den = 10**digits
    a = int(mp.floor(mid * den))
    r = F(a, den)
    s = F(a + 1, den)
    assert test(r) < 0 < test(s)
    assert value(1 / (3 + r), m, n) < F(1, 2) < value(1 / (3 + s), m, n)
    return mp.nstr(3 + mid, 25), mp.nstr(mid, 19), a, den


def exact(N, L):
    q = mp.mpf(1) / L
    D = (1 - q) / (1 + q)
    m = N // 2
    n = N - m
    g = value(q, m, n)
    H = dwell(q, N)
    H0 = (1 + 1 / (2 * D)) / 4
    if g <= mp.mpf(".5") or m == 1:
        delta = H - H0
    else:
        delta = gap(q, m, n) / 8
    old = (q**n / (1 - q**n) + q**m / (1 - q**m)) / (8 * D)
    return [
        N,
        L,
        *[mp.nstr(r, 20) for r in (g, H, H0, delta, old, delta / power(q, m))],
    ]


def general(N, L):
    p = mp.mpf(1) / L
    b = 1 / (mp.sqrt(L - 1) - 1)
    q = 1 / (1 + (L - 1) * b)
    H = mp.mpf(".5") - (1 - 1 / mp.sqrt(L - 1)) ** 2 / 4
    x = (1 - p) / (1 + p)
    y = (1 - q) / (1 + q)

    def z(m):
        return (
            q ** (N - m) / (x * (1 - q ** (N - m))) + p**m / (y * (1 - p**m))
        ) / (4 * (1 + b))

    def new(m):
        return teamscale(p, q, m, N - m) / (4 * (1 + b))

    old, i = min((z(i), i) for i in range(1, N // 2 + 1))
    bound, j = min((new(j), j) for j in range(2, N // 2 + 1))
    return [N, L, i, j, *[mp.nstr(r, 21) for r in [H, old, bound, old / bound]]]


if __name__ == "__main__":
    rows = []
    for N in range(3, 15):
        rows.append([N, *boundary(N)])
        print(*rows[-1][:3], flush=True)
    pd.DataFrame(
        rows, columns=["N", "threshold_rounded", "offset_from_3", "a", "denominator"]
    ).to_csv("results/boundary.csv", index=False)
    rows = [exact(N, L) for L in [3, 3.25, 3.5, 4, 4.75, 5] for N in range(3, 19)]
    df = pd.DataFrame(
        rows, columns=["N", "L", "g", "H", "silent", "gain", "old_bound", "gain_over_R"]
    )
    df.to_csv("results/exact.csv", index=False)
    print(df.query("N<=12 and L==4").to_string(index=False))
    rows = [general(N, L) for L in [6, 9, 16, 100] for N in range(4, 23)]
    df = pd.DataFrame(
        rows,
        columns=[
            "N",
            "L",
            "old_m",
            "new_m",
            "silent",
            "old_bound",
            "new_bound",
            "factor",
        ],
    )
    df.to_csv("results/any_latency.csv", index=False)
    print(df.query("N<=10 and L==9").to_string(index=False))
