"""Explore binary rounding at the sharp face of the group bound."""

from fractions import Fraction as F
from itertools import product
from pathlib import Path
from math import isfinite
import pandas as pd
import causal as c


def replay(q, N, add):
    G = c.peak(q, N) + add
    j = N // 2
    u = c.block(q, j, N - j)
    tail = [(int(i < j), q) for i in range(N)]

    def grow(t, state, u0, worst):
        if t == N:
            yield "", float(G + state[0] - state[1]), float(worst)
            return
        v = c.lock(state, *tail[t], tail[t + 1 :], G) if t else u0
        for side, k in enumerate([q, 1]):
            y = tail[t][0] + k * v
            s = c.update(state, y, G) if t else (y - G, y)
            if abs(y) > 100 or not isfinite(y):
                yield str(side) + "?" * (N - t - 1), float("inf"), float(abs(y))
            else:
                for path, g, hi in grow(t + 1, s, u0, max(worst, abs(y))):
                    yield str(side) + path, g, hi

    return list(grow(0, None, u, 0))


if __name__ == "__main__":
    rows = []
    for N in range(3, 11):
        for method, q, margin in [
            ("float", 0.25, 0.0),
            ("plus_1e-10", 0.25, 1e-10),
            ("plus_1e-6", 0.25, 1e-6),
            ("exact", F(1, 4), 0),
        ]:
            data = replay(q, N, margin)
            target = float(c.peak(q, N)) + margin
            viol = sum(2 ** s.count("?") for s, g, x in data if g > target + 1e-9)
            gmax = max(g for _, g, x in data)
            print(
                N,
                method,
                "out of",
                2**N,
                "viol",
                viol,
                "worst difference",
                gmax - target,
                flush=True,
            )
            rows.extend([[N, method, s, g, x, target] for s, g, x in data])
            if method == "exact":
                assert viol == 0
    pd.DataFrame(
        rows, columns=["N", "mode", "corner", "spread", "max_abs", "target"]
    ).to_csv("results/resolution.csv", index=False)
