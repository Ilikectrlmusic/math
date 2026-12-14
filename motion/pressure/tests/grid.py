"""Exhaust endpoint gains, observation-error signs and reset on the finite scalar bound.
Independent rational implementation. Does not call the simulation engine.
"""

from pathlib import Path
from fractions import Fraction as F
from itertools import product
import sys, json, csv

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from certify import exact


def one(w, nu, bits):
    row = json.loads(Path("results/candidates.json").read_text())[str(w)]
    design = exact(str(w), row)
    L, q, G, cut = map(design.get, ("L", "q", "G_upper", "threshold"))
    Q = F(1, 2**bits)
    eps = F(1, 100000)
    kick = F(1, 100)
    h = (eps - 2 * nu * (G + 4)) / (G + Q)
    e = 2 * nu / h
    assert 64 * L * e <= kick and design["padding"] >= F(1, 8)
    amp = 1 + e
    radii = {}
    for who, z in enumerate([design["c"], design["v"]]):
        pilot = 2 * z / (1 - q)
        for k, load, sign in product([q, (q + 1) / 2, 1], [-1, 0, 1], (-1, 1)):
            A = amp * pilot * k - load
            s = max(q * amp * pilot - 1, min(amp * pilot + 1, A + sign * e))
            ell = max(q, (s / amp - 1) / pilot)
            hi = min(1, (s / amp + 1) / pilot)
            assert ell <= k <= hi
            for bit in (0, 1):
                if who == 0 and int(2 * s / amp > cut) != bit:
                    continue
                target = amp * design["yp" if bit else "ym"]
                v = 2 * (target - 2 * s) / (ell + hi)
                amount = max(abs(round(v / Q)), -(-kick // Q))
                dv = Q * amount * (1 if v >= 0 else -1)
                Y = 2 * A + k * dv
                values = []
                for i, j in product((-1, 1), repeat=2):
                    V = A + i * e / 2
                    Ym = Y + j * e / 2
                    fit = max(q, min(1, (Ym - V - s) / dv))
                    end = Y + A - k * (s + Ym) / fit
                    assert abs(end) < F(1, 2)
                    values.append(end)
                radii.setdefault((who, bit), []).append(
                    (A, Y, min(values), max(values))
                )
    worst = 0
    for bit in (0, 1):
        for c, l in product(radii[0, bit], radii[1, bit]):
            peak = (
                max(abs(c[0] - l[0]), abs(c[1] - l[1]), c[3] - l[2], l[3] - c[2])
                * h
                / eps
            )
            assert peak <= 1
            worst = max(worst, peak)
    return [
        int(L),
        str(nu),
        bits,
        float(h / eps),
        float(h * design["S"] / eps - 1),
        float(worst),
    ]


if __name__ == "__main__":
    a = [
        one(w, F(1, 10**n), b)
        for w, n, b in product([3, 4, 5], [11, 13, 18], [8, 10, 12, 14, 16, 18, 36])
    ]
    with open("results/grid_exact.csv", "w", newline="") as f:
        t = csv.writer(f, lineterminator="\n")
        t.writerow(["L", "noise", "bits", "H", "relative", "sampled_worst"])
        t.writerows(a)
    print("exact grid checks", len(a), "max sampled peak", max(x[-1] for x in a))
