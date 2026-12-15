"""Exploration of epigraph LP with support separation."""

import numpy as np
from scipy.optimize import linprog


def setup(L):
    q = 1 / L
    D = (1 - q) / (1 + q)
    w = np.sqrt(L - 1)
    S = 8 * (L - 1) / (3 * L - 1) if L <= 5 else 4 * w * w / (w * w + 2 * w - 1)
    return q, D, S, S / 2 - 1


def acoef(zero, q, d, sign):
    if sign == 1:
        return 4 * d * (1 - d) / ((1 - q) * (1 + d))
    return -4 * q * d * (1 + d) / ((1 - q) * (1 - d))


def support(q, z, y, sign):
    D = (1 - q) / (1 + q)
    if sign == 1:
        C = 4 * z / (1 - q)
        d = D if C + y <= 2 else min(D, max(0, np.sqrt(2 * C / (C + y - 2)) - 1))
    else:
        C = 4 * q * z / (1 - q)
        d = 0 if C + 2 + y <= 0 else min(D, max(0, 1 - np.sqrt(2 * C / (C + 2 + y))))
    return d, (2 - sign * y) * d + acoef(0, q, d, sign) * z


def run(L, bit=False):
    q, D, S, Z = setup(L)
    # x=c,v,y+,y-,G
    A = [[1, -q, 0, 0, -(1 - q) / 2], [-1, 1, 0, 0, 0]]
    b = [-(1 - q), 0]
    for _ in range(100):
        s = linprog(
            [0, 0, 0, 0, 1],
            A_ub=A,
            b_ub=b,
            bounds=[(0, Z), (0, Z), (-5, 5), (-5, 5), (2, S + 1)],
            method="highs",
            options={
                "primal_feasibility_tolerance": 1e-10,
                "dual_feasibility_tolerance": 1e-10,
            },
        )
        assert s.success, s.message
        c, v, yp, ym, G = s.x
        opt = 2 + 2 * (c - q * v) / (1 - q)
        for sign, y in [(1, yp), (-1, ym)]:
            a, ar = support(q, c, y, sign)
            for f in [1, -1]:
                d, dr = support(q, v, y, f)
                opt = max(opt, ar + dr)
                row = [acoef(0, q, a, sign), acoef(0, q, d, f), 0.0, 0.0, -1]
                row[2 if sign == 1 else 3] = -sign * a - f * d
                A.append(row)
                b.append(-2 * (a + d))
        if bit:
            tabs = [
                max(
                    (support(q, v, y, f)[1], f, support(q, v, y, f)[0]) for f in [-1, 1]
                )
                for y in (yp, ym)
            ]
            (R, p, d), (W, m, e) = tabs
            opt = max(opt, (R + W + D * (yp - ym)) / 2)
            A.append(
                [0, acoef(0, q, d, p) + acoef(0, q, e, m), D - p * d, -D - m * e, -2]
            )
            b.append(-2 * (d + e))
        if opt - G < 1.1e-9:
            break
    plus = support(q, c, yp, 1)
    minus = support(q, c, ym, -1)
    lp = [max(support(q, v, y, f)[1] for f in [-1, 1]) for y in (yp, ym)]
    return np.array(
        [
            L,
            _ if type(_) == int else 0,
            c,
            v,
            yp,
            ym,
            G,
            S - G,
            plus[0],
            minus[0],
            (2 * G - sum(lp) - D * (yp - ym)),
            opt - G,
        ]
    )


if __name__ == "__main__":
    for L in (4, 5, 5.01, 5.2, 6, 7, 10, 17, 26, 50, 101, 401, 2501, 10001, 1000001):
        try:
            print(" ".join(f"{v:.7g}" for v in run(L)), flush=True)
        except AssertionError as e:
            print("error", L, str(e)[:100])
