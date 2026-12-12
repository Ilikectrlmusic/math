"""Rigorous finite-budget enclosures of the actual causal value, not just the flag relaxation."""

from .oracle import run, build, solve, verify, save
from .vector import state_graph, ranges
from tempfile import TemporaryDirectory
from fractions import Fraction as F
from pathlib import Path
import csv, numpy as np


def read(name):
    with Path("results", name + ".csv").open() as f:
        return list(csv.DictReader(f))


def entry(key, row, safe, margin):
    B = int(row["B"])
    low = 1 - F(row["rate"])
    high = 1 - F(safe["rate"])
    assert low <= high
    return dict(
        model=key,
        B=B,
        allowance=margin,
        lower=str(low),
        upper=str(high),
        scaled_low=float(B * (low - F(1, 2))),
        scaled_high=float(B * (high - F(1, 2))),
        gap=float(high - low),
        period=safe["period"],
        safe_word=safe["word"],
    )


def go():
    data = read("oracle")
    out = run([int(row["B"]) - 24 for row in data], {4072})
    safe = [entry("ring", row, r, 24) for row, r in zip(data, out)]
    with TemporaryDirectory() as d:
        fun = build(d)
        for row in read("vector"):
            B = int(row["B"])
            G = state_graph(B, 5)
            cert, it = solve(fun, G, 0)
            r = verify(G, 0, cert)
            assert all(c <= 7 * B - 5 for c, waste in ranges(r["word"]))
            safe.append(entry("vector", row, r, 5))
            if B == 80:
                np.savez_compressed("data/vector_B80_less5.npz", **cert)
            del G, cert
            print("vector", B, r["rate"], it, flush=True)
    save(safe, "results/enclosures.csv")
    for r in safe:
        print(
            r["model"],
            r["B"],
            r["lower"],
            r["upper"],
            r["scaled_low"],
            r["scaled_high"],
            flush=True,
        )


if __name__ == "__main__":
    go()
