"""All conditional endpoint products at dyadic q. Exact rational arithmetic."""

from pathlib import Path
from fractions import Fraction as F
from itertools import product
from copy import copy
import sys, pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bits import Board, dyadic, fallback, local, constants
from causal import dwell


def test(N, bits, q=F(1, 4)):
    sil = fallback(N, bits)
    G, p, C = constants(q, N, sil)
    alpha = [q * p + 1] * (N // 2) + [p - 1] * (N - N // 2)
    target = 2 + p * (1 - q)
    H = dwell(q, N)
    assert 0 <= H - 1 / target <= F(1, 1 << bits)
    rows = []

    def walk(j, B, history, seq):
        if j == N:
            d = max(history) - min(history)
            assert d <= target + F(20, 1 << bits), (d, target, N, bits)
            rows.append(
                [N, bits, sil, seq, float(d), float(d - target), float(H - 1 / target)]
            )
            return
        if sil:
            i = j
            delta = local(q, p, alpha[i])
        else:
            i, delta = B.move()
        w = dyadic(delta, bits)
        for tag, k in enumerate((q, F(1))):
            a = alpha[i]
            y = a + k * w
            branch = copy(B)
            if not sil:
                branch.reveal(y)
            walk(j + 1, branch, history + [a + y], seq + str(tag))

    # Hold the true observed slopes fixed at the chosen boundary. Here the
    # pilot is exact; all torque increments and public packets are quantized.
    walk(0, None if sil else Board(q, alpha, bits), [], "")
    print(
        N,
        bits,
        "local" if sil else "ordered",
        "count",
        len(rows),
        "max excess",
        max(y[-2] for y in rows),
        flush=True,
    )
    return rows


if __name__ == "__main__":
    rows = []
    for N in (3, 4, 5, 6, 7, 8, 9, 10):
        for b in [12, 24, 40]:
            rows.extend(test(N, b))
    pd.DataFrame(
        rows,
        columns=[
            "N",
            "fractional_bits",
            "silent",
            "sequence",
            "peak2",
            "excess",
            "limit_loss",
        ],
    ).to_csv("results/board.csv", index=False)
