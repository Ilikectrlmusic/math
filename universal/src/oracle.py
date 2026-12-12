"""Solve the finite restart reservoir exactly. The verifier does not use policy iteration."""

from pathlib import Path
from tempfile import TemporaryDirectory
import ctypes as c
import subprocess
import json
from fractions import Fraction as F
import numpy as np
import csv
import time
from .phase_graph import costs, examples


def build(d):
    path = Path(d) / "oracle.so"
    subprocess.run(
        [
            "c++",
            "-std=c++17",
            "-O3",
            "-fPIC",
            "-shared",
            str(Path(__file__).with_name("exact.cpp")),
            "-o",
            str(path),
        ],
        check=True,
    )
    f = c.CDLL(str(path)).mean
    f.argtypes = [c.c_int] * 3 + [c.c_void_p] * 6
    return f


def solve(f, G, B):
    n = len(G["dest"])
    m = n * (B + 1)
    arrays = [np.ascontiguousarray(z, dtype=np.int32) for z in (G["dest"], G["f"])]
    p, q, h = [np.zeros(m, dtype=np.int64) for _ in range(3)]
    pol = np.zeros(m, dtype=np.int8)
    it = f(n, m, B, *[x.ctypes.data for x in arrays + [p, q, h, pol]])
    if it <= 0:
        raise ArithmeticError(it)
    return dict(p=p, q=q, h=h, pol=pol), it


def verify(G, B, C):
    """The gain cannot increase on an edge, and each equal-gain edge has a telescoping bias.
    Along the proposed policy equality holds. Every directed cycle must have constant gain.
    """
    p, q, h, pol = [C[key] for key in ["p", "q", "h", "pol"]]
    n = len(G["dest"])
    m = n * (B + 1)
    assert all(x.shape == (m,) for x in (p, q, h, pol))
    assert (
        ((pol == 0) | (pol == 1)).all()
        and (q > 0).all()
        and (p >= 0).all()
        and (q <= m).all()
    )
    assert (p <= q).all() and h.max() < 10**14 and h.min() > -(10**14) and m < 10**8
    for l in range(0, m, 50000):
        t = np.arange(l, min(l + 50000, m), dtype=np.int64)
        z, x = divmod(t, B + 1)
        for b in (0, 1):
            y = np.maximum(x + G["f"][z, b], 0)
            assert not np.any((y > B) & (pol[t] == b))
            feasible = y <= B
            i = t[feasible]
            j = G["dest"][z[feasible], b] * (B + 1) + y[feasible]
            diff = p[i] * q[j] - p[j] * q[i]
            assert (diff >= 0).all()
            equal = diff == 0
            assert np.all(equal | (pol[i] != b))
            a = i[equal]
            v = j[equal]
            assert (q[a] == q[v]).all()
            cost = h[a] - h[v] + p[a] - b * q[a]
            assert (cost >= 0).all() and np.all((cost == 0) | (pol[a] != b))
    # Recover an actual periodic trajectory for the largest gain.
    idx = 0
    for l in range(0, m, 50000):
        t = np.arange(l, min(l + 50000, m))
        while True:
            higher = t[p[t] * q[idx] > p[idx] * q[t]]
            if not len(higher):
                break
            idx = int(higher[0])
    best = F(int(p[idx]), int(q[idx]))
    seen = {}
    word = []
    states = []
    while idx not in seen:
        seen[idx] = len(word)
        b = int(pol[idx])
        z, x = divmod(idx, B + 1)
        word.append(b)
        states.append(idx)
        idx = int(G["dest"][z, b] * (B + 1) + max(0, x + G["f"][z, b]))
    cut = seen[idx]
    word = word[cut:]
    states = states[cut:]
    assert F(sum(word), len(word)) == best
    tolls = [int(G["pen"][i // (B + 1), bit]) for i, bit in zip(states, word)]
    raw = [int(G["f"][i // (B + 1), bit]) for i, bit in zip(states, word)]
    # Independent calculation of the maximum cyclic excursion of a given word.
    assert sum(raw) <= 0
    hist = np.cumsum([0] + raw + raw)
    cap = int(max(hist - np.minimum.accumulate(hist)))
    assert cap <= B
    return dict(
        nstates=m,
        rate=str(best),
        period=len(word),
        start=states[0],
        word="".join(map(str, word)),
        actual_cap=cap,
        unscaled_toll=sum(tolls),
        discard=-sum(raw),
        scaled=float((F(1, 2) - best) * B),
    )


def run(Bs, store, family=2):
    rows = []
    d = Path("data")
    d.mkdir(exist_ok=True)
    G = costs(examples(family))
    with TemporaryDirectory() as td:
        solver = build(td)
        for B in Bs:
            start = time.monotonic()
            C, it = solve(solver, G, B)
            row = verify(G, B, C)
            if B in store:
                np.savez_compressed(d / f"proof_k{family}_B{B}.npz", **C)
            row.update(B=B, iterations=it, k=family)
            rows.append(row)
            print(
                family,
                B,
                row["rate"],
                row["period"],
                row["scaled"],
                it,
                round(time.monotonic() - start, 3),
                flush=True,
            )
    return rows


def save(rows, dest):
    with open(dest, "w") as g:
        a = csv.DictWriter(g, fieldnames=rows[0])
        a.writeheader()
        a.writerows(rows)


if __name__ == "__main__":
    rows = run(
        json.loads(Path("config.json").read_text())["case_values"],
        {64, 256, 1024, 4096},
    )
    save(rows, "results/oracle.csv")
