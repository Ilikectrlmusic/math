"""Two simultaneously active resources. Independent word audit uses cyclic triples."""

from tempfile import TemporaryDirectory
from fractions import Fraction as F
import time
import numpy as np
from .oracle import build, solve, verify, save


def state_graph(B, allowance=0):
    R = 7 * B + 1 - allowance
    n = 4 * R**2
    v = np.arange(n)
    hist, s = divmod(v, R**2)
    x, y = divmod(s, R)
    dest, fail, pen = [np.zeros((n, 2), dtype=np.int32) for _ in range(3)]
    for b in (0, 1):
        h = 2 * hist + b
        p = ~np.isin(h, [0, 7, 2, 5])
        z = np.where(hist % 2 == b, 1, -2)
        nx = np.maximum(0, x + 12 * b - 6 + z + p)
        ny = np.maximum(0, y + 12 * b - 6 - z + p)
        ok = (nx < R) & (ny < R)
        pen[:, b] = p
        fail[:, b] = ~ok
        dest[:, b] = np.where(ok, (h % 4) * R**2 + nx * R + ny, 0)
    return dict(dest=dest, f=fail, pen=pen)


def ranges(w):
    # This list calculation is independent of state indices and the compiler.
    dx = []
    dy = []
    for i, b in enumerate(w):
        trip = w[(i - 2) % len(w)] + w[i - 1] + b
        p = int(trip not in ("000", "111", "010", "101"))
        z = 1 if b == w[i - 1] else -2
        dx.append(12 * int(b) - 6 + z + p)
        dy.append(12 * int(b) - 6 - z + p)

    def audit(step):
        cap = v = 0
        for a in step + step:
            v = max(0, v + a)
            cap = max(cap, v)
        assert sum(step) <= 0
        return cap, -sum(step)

    return audit(dx), audit(dy)


def run():
    rows = []
    with TemporaryDirectory() as d:
        fun = build(d)
        for B in (1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 80):
            t = time.monotonic()
            G = state_graph(B)
            cert, it = solve(fun, G, 0)
            row = verify(G, 0, cert)
            row.pop("actual_cap")
            row.pop("discard")
            (c1, d1), (c2, d2) = ranges(row["word"])
            assert max(c1, c2) <= 7 * B
            r = F(row["rate"])
            row.update(
                B=B,
                iterations=it,
                xcap=c1,
                ycap=c2,
                xdiscard=d1,
                ydiscard=d2,
                scaled=float(B * (F(1, 2) - r)),
            )
            print(
                B,
                len(G["dest"]),
                r,
                row["period"],
                c1,
                c2,
                row["scaled"],
                it,
                round(time.monotonic() - t, 3),
                flush=True,
            )
            rows.append(row)
            if B in (8, 32, 80):
                np.savez_compressed(f"data/vector_B{B}.npz", **cert)
            del G, cert
    save(rows, "results/vector.csv")


if __name__ == "__main__":
    run()
