"""Check both sides of sharp tree values against fixed-order elimination."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fractions import Fraction as F
import pandas as pd
from itertools import permutations, product
from eliminate import feasible, play
from bounds import width, path, profile, central


def run():
    rows = []
    for L in [3, 4, 5]:
        q = F(1, L)
        for n in range(4, 10):
            box = profile(q, n)
            E = path(n)
            G = width(q, n - 1)
            opts = (
                list(permutations(range(n)))
                if n <= 6
                else [tuple(central(n)), tuple(range(n)), tuple(reversed(range(n)))]
            )
            yes = 0
            for order in opts:
                table = feasible(E, box, order, G, F(1), True)
                ok = table is not None
                smaller = feasible(E, box, order, G - F(1, 10**12), F(1))
                assert not smaller, (L, n, order)
                if list(order) == central(n):
                    assert ok
                if ok:
                    yes += 1
                rows.append((L, n, str(order), str(G), ok, smaller))
            print("profile", L, n, G, yes, "/", len(opts), flush=True)
    pd.DataFrame(rows, columns=["L", "n", "order", "G", "attained", "below"]).to_csv(
        "results/path_orders.csv", index=False
    )
    rows = []
    for L in [3, 4, 5]:
        q = F(1, L)
        for n in range(4, 11):
            E = path(n)
            G = width(q, n - 1)
            seq = central(n)
            checks = 0
            for zz in product([0, 1], repeat=n):
                box = [(v, q) for v in zz]
                table = feasible(E, box, seq, G, F(1), True)
                assert table is not None, (L, n, zz, G)
                if n <= 6:
                    for k in product([q, F(1)], repeat=n):
                        y = play(table, box, k)
                        assert max(abs(y[i] - y[j]) for i, j in E) <= G
                        checks += 1
            rows.append([L, n, str(seq), str(G), 2**n, checks])
            print("binary types", rows[-1], flush=True)
    pd.DataFrame(rows, columns=["L", "n", "order", "G", "corners", "branches"]).to_csv(
        "results/path_boxes.csv", index=False
    )


if __name__ == "__main__":
    run()
