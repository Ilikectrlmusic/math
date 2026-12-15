"""A small integer-tableau simplex for max c*x with A*x<=b, x>=0, b>=0.

The pivot choices obey Bland's rule. The tableau maintains one common positive
denominator. Each row of (A,b) is multiplied by its own denominator at input.
For testing, pass checked=True to test exact divisibility at every pivot.
"""
from math import lcm, gcd
from fractions import Fraction as F


def int_row(row):
    factor = lcm(*(x.denominator for x in row))
    vec = [int(x.numerator)*(factor//x.denominator) for x in row]
    shared = gcd(factor, *vec)
    return [x//shared for x in vec], factor//shared


def solve(rows, n, checked=False):
    """Maximize variable 0. Sparse rows are (terms, rhs), terms may repeat indices."""
    m = len(rows)
    T = []
    scales = []
    for terms, b in rows:
        assert b >= 0, (terms, b)
        row = [0]*n+[b]
        for i, v in terms:
            row[i] += v
        vec, scale = int_row(row)
        T.append(vec)
        scales.append(scale)
    T.append([1]+[0]*n)
    B = list(range(n, n+m))
    N = list(range(n))
    den = 1
    pivots = 0
    while True:
        col = min((j for j in range(n) if T[m][j] > 0), key=N.__getitem__, default=None)
        if col is None:
            break
        i0 = -1
        for i in range(m):
            u = T[i][col]
            if u <= 0:
                continue
            if i0 == -1:
                i0 = i
            else:
                diff = T[i][-1]*T[i0][col]-T[i0][-1]*u
                if diff < 0 or (diff == 0 and B[i] < B[i0]):
                    i0 = i
        if i0 < 0:
            raise ArithmeticError("unbounded")
        pivot = T[i0]
        p = pivot[col]
        for i, row in enumerate(T):
            if i == i0:
                continue
            h = row[col]
            if h == 0 and p == den:
                continue
            if checked:
                assert all((x*p-h*y) % den == 0 for x, y in zip(row,pivot))
            T[i] = [(x*p-h*y)//den for x, y in zip(row,pivot)]
            T[i][col] = -h
        pivot[col] = den
        den = p
        B[i0], N[col] = N[col], B[i0]
        pivots += 1
        if pivots > 50000:
            raise ArithmeticError("unexpected pivot count")
    x = [F(0)]*n
    for i, variable in enumerate(B):
        if variable < n:
            x[variable] = F(T[i][-1], den)
    y = {}
    for j, variable in enumerate(N):
        if variable >= n and T[m][j] != 0:
            r = variable-n
            y[r] = F(-T[m][j]*scales[r], den)
    assert x[0] == -F(T[m][-1], den) == sum(mult*rows[i][1] for i,mult in y.items())
    assert min(x) >= 0 and min(y.values()) > 0
    return x,y,pivots

