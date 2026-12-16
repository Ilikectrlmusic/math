"""Finite-state upper constructions, an independent cone audit, and symbolic identities."""

import sympy as sp
import mpmath as mp
from src.restart import *
import pandas as pd
from itertools import product
from pathlib import Path
from experiments.laws import brute


def arithmetic():
    mp.mp.dps = 70
    irr = 2 * mp.log(mp.mpf(14) / 13) / mp.log(mp.mpf(8) / 7)

    def delta(a):
        R = mp.mpf(5) / 4 + mp.sqrt(a * a + mp.mpf(9) / 16)
        D = (1 + mp.mpf(5) / 4 * a / (R - mp.mpf(5) / 4)) / 2
        return D**2 - R / (a + 1)

    root = mp.findroot(delta, (1, mp.mpf(9) / 5))
    print("rational intercept a", mp.nstr(root, 27), "irrational beta", mp.nstr(irr, 27))
    out = []
    for name, b in [("unit", mp.mpf(1)), ("irr", irr)]:
        for s in [2**i for i in range(3, 20)]:
            # integer locks, causal calendar. A period counter and previous output suffice.
            d = 1
            while mp.ceil(b * d) - b * d > mp.mpf(d) / s:
                d += 1
            h = int(mp.ceil(b * d))
            states = 2 * (d * 2 * s + h)
            cost = (d * s + h) / (2 * d * s + h)
            out.append(
                dict(
                    example=name,
                    beta=float(b),
                    s=s,
                    period_blocks=d,
                    excess_locks=h,
                    states=states,
                    scaled_states=states / s,
                    scaled_gap=(cost - 0.5) * s,
                    constant=float(b / 4),
                )
            )
            assert mp.mpf(0) <= mp.mpf(h) / d - b <= mp.mpf(1) / s
    pd.DataFrame(out).to_csv("results/memory.csv", index=False)


def audit():
    t, u, a = sp.symbols("t u a", positive=True)
    b = u * t
    c = u / t
    d = (b - c) / 2
    B = (b + c) / 2
    X = sp.Matrix([[a, c], [b, a]])
    J = sp.Matrix([[0, 1], [1, 0]])
    P = (X - (a - u) * sp.eye(2)) / (2 * u)
    r = sp.sqrt(a * a + d * d)
    Q = (X * J - (B - r) * sp.eye(2)) / (2 * r)
    D = (1 + B * a / (u * r)) / 2
    for eq in (P * P - P, Q * Q - Q, X * P - (a + u) * P, (X * J) * Q - (B + r) * Q):
        assert eq.applyfunc(sp.simplify) == sp.zeros(2)
    assert sp.simplify(sp.trace(P * Q) - D) == 0
    assert sp.simplify((a * B) ** 2 - u**2 * r**2 - d * d * (a * a - u * u)) == 0
    assert sp.simplify((a + b * t) - (c + a * t) - (t - 1) * (b + u + c - a)) == 0
    h, e, p = sp.symbols("h e p")
    M = sp.Matrix([[1 - p * (h - 1 + e), 1 - e], [-p * (1 - e), e]])
    assert sp.expand(M.det() - e - p * (1 - (h + 1) * e)) == 0
    print("symbolic identities checked")
    rows = []
    for z in [plant(0.38716174)[0], plant(0.445)[0], Pair(3 / 5, 2 / 3, 1 / 6)]:
        for s in range(1, 13):
            ar = brute(z, s)
            t = ar[3]
            # all pairs of words of length s/2 at the even orders
            if s % 2 == 0:
                one = brute(z, s // 2)[3]
                gap = np.outer(one, one).ravel() - t
                assert np.min(gap) > -1.0e-11
                rows.append(
                    dict(
                        a=z.a,
                        b=z.b,
                        c=z.c,
                        length=s,
                        slack=min(gap),
                        sandwich_error=abs(z.factor(s) - t.max()),
                    )
                )
    pd.DataFrame(rows).to_csv("data/cone.csv", index=False)


if __name__ == "__main__":
    arithmetic()
    audit()
