"""Exact interval verification of the floating-point minimax values, independent
of derivative root-finding. Bernstein coefficients bound a polynomial on [0,1]."""

from math import comb
from fractions import Fraction as F
from src.interval import box, bounds, Box, S, exponential, rational


def add(a, b):
    return [
        (a[i] if i < len(a) else box(0)) + (b[i] if i < len(b) else box(0))
        for i in range(max(len(a), len(b)))
    ]


def scale(a, s):
    return [x * s for x in a]


def mul(a, b):
    out = [box(0)] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i + j] = out[i + j] + x * y
    return out


def polynomial(gaps, low, high):
    # Build the ordered matrix polynomial directly: independent of the trace-gap formula.
    p = [box(low), box(high - low)]
    I = [[[box(int(i == j))] for j in range(2)] for i in range(2)]
    M = I
    determinant = [box(1)]
    for h in gaps:
        e = exponential(h)
        s = 1 - e
        N = [[add([box(1)], scale(p, s - h)), [s]], [scale(p, -s), [e]]]
        M = [
            [add(mul(N[i][0], M[0][j]), mul(N[i][1], M[1][j])) for j in range(2)]
            for i in range(2)
        ]
        determinant = mul(determinant, add([e], scale(p, s - e * h)))
    return add(M[0][0], M[1][1]), determinant


def jury(gaps, low, high, r):
    t, d = polynomial(gaps, low, high)
    rr = [box(r * r)]
    return [add(rr, scale(d, -1)), add(add(rr, d), scale(t, -r)), add(add(rr, d), scale(t, r))]


def bernstein(poly):
    n = len(poly) - 1
    return [sum(poly[j] * F(comb(k, j), comb(n, j)) for j in range(k + 1)) for k in range(n + 1)]
