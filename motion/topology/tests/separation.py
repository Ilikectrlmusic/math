"""D6 rational tests, all root locations. Explicit verification of a five-point policy."""

from pathlib import Path
from fractions import Fraction as F
import sys
from itertools import product
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from eliminate import feasible
from bounds import base, path
from messages import solve


def root(n, i):
    order = sorted(range(n), key=lambda j: abs(j - i))
    return {j: (None if i == j else j + 1 if j < i else j - 1) for j in order}, order


def check():
    rows = []
    for L in (3, 4, 5, 10):
        q = F(1, L)
        D = base(q)
        for n in range(5, 32):
            b = [(F(0), q)] + [(F(1, 2), q)] * (n - 2) + [(F(1), q)]
            m = (n - 3) // 2
            lowV = D * (1 - q) / (2 * (1 + q ** (n - 2)))
            highV = D * (1 - q) / (2 * (1 - q**m))
            lowC = (1 - q) / (2 * (1 + 2 * q))
            highC = (1 - q) / (2 * (1 + 2 * q - q ** (m + 1)))
            for i in range(n):
                par, order = root(n, i)
                assert solve(par, order, b, lowC) is None
                if i == n // 2:
                    assert solve(par, order, b, highC) is not None
            seq = (
                [0, n - 1]
                + [x for i in range(1, m + 1) for x in (i, n - 1 - i)]
                + list(range(m + 1, n - 1 - m))
            )
            for G in [highV, lowV - F(1, 10**10)]:
                assert feasible(path(n), b, seq, G, F(1)) == (G == highV)
            # Exact homogeneous suffix lower value when one endpoint is removed
            one = [(0, q)] + [(F(1, 2), q)] * (n - 2)
            for G in [lowV, lowV - F(1, 10**10)]:
                assert feasible(path(n - 1), one, list(range(n - 1)), G, F(1)) == (
                    G == lowV
                )
            rows.append(
                [L, n, *map(str, (lowV, highV, lowC, highC)), int(highV < lowC)]
            )
    pd.DataFrame(
        rows,
        columns=[
            "L",
            "n",
            "free_lower",
            "free_upper",
            "root_lower",
            "root_upper",
            "separated",
        ],
    ).to_csv("results/separation.csv", index=False)
    print(len(rows), "D6 parameter sizes. Root exclusions:", sum(x[1] for x in rows))
    q = F(1, 4)
    G = F(6, 25)
    for gains in product((q, 1), repeat=4):
        ends = [F(4, 5) * gains[0], 1 - F(4, 5) * gains[1]]
        y = [F(1, 2)] * 5
        for i, z in enumerate(ends):
            x = z - F(1, 2)
            y[i * 4] = z
            y[1 + 2 * i] += gains[2 + i] * max(0, abs(x) - G) / q * (1 if x > 0 else -1)
        assert max(abs(y[i] - y[j]) for i, j in path(5)) <= G
    print("D6 finite witness passes")


if __name__ == "__main__":
    check()
