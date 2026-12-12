"""Offline rechecks. No optimizer or outside service is called."""

from pathlib import Path
import unittest
import csv
import itertools
from fractions import Fraction as F
import json
import numpy as np
import sympy as sy
from src.oracle import verify
from src.phase_graph import costs, examples, distances
from src.vector import state_graph, ranges
from src.positive import plants
from src.extended import perturb, lifted
from src.finite_game import experiment


def table(file):
    with open(file) as stream:
        return list(csv.DictReader(stream))


def word_audit(G, row):
    w = row["word"]
    assert F(w.count("1"), len(w)) == F(row["rate"])
    m = G["m"]
    seq = (w * (m // len(w) + 1))[-m:] + w
    scores = []
    for i, b in enumerate(w):
        score = (
            G["orig"].get(seq[i : i + m + 1], G["default"])
            + G["H"] * (2 * int(b) - 1) // 2
        )
        scores.append(score)
    d = v = 0
    for a in scores + scores:
        v = max(0, v + a)
        d = max(d, v)
    assert d == int(row["actual_cap"]) <= int(row["B"])
    assert -sum(scores) == int(row["discard"]) >= 0


def karp_from_all(G, B):
    # Dynamic programming from free initial vertex, independent of the policy solver.
    n = len(G["dest"]) * (B + 1)
    V = np.full((n + 1, n), -(10**8), dtype=np.int64)
    V[0, :] = 0
    edges = []
    for u in range(n):
        h, q = divmod(u, B + 1)
        for b in (0, 1):
            v = max(q + G["f"][h, b], 0)
            if v <= B:
                edges.append((u, G["dest"][h, b] * (B + 1) + v, b))
    i, j, b = np.array(edges).T
    for m in range(1, n + 1):
        np.maximum.at(V[m], j, V[m - 1, i] + b)
    # Free initial vertex. The average of any path ending on a reachable cycle
    # obeys the usual maximum-cycle-mean formula via a super-source.
    return max(
        min(F(int(V[n, k] - V[l, k]), n - l) for l in range(n) if V[l, k] >= 0)
        for k in range(n)
        if V[n, k] >= 0
    )


class Checks(unittest.TestCase):
    def test_automata_and_direction(self):
        for k in (1, 2, 3, 4, 5, 8):
            G = costs(examples(k))
            self.assertTrue(
                np.all(
                    distances(G)
                    == (np.arange(2 * k)[None, :] - np.arange(2 * k)[:, None]) % (2 * k)
                )
            )

            def state(s):
                while s not in G["ids"]:
                    s = s[1:]
                return G["ids"][s]

            for tup in itertools.product("01", repeat=G["m"] + 1):
                x = "".join(tup)
                i = state(x[:-1])
                b = int(x[-1])
                self.assertEqual(G["dest"][i, b], state(x[1:]))
                self.assertEqual(G["pen"][i, b], G["orig"].get(x, G["default"]))
            self.assertGreaterEqual(G["H"], (G["m"] + 1) * G["default"])
            self.assertLess(perturb(k)["distortion_bound"], F(1, 10**6))

    def test_oracle(self):
        G = costs(examples(2))
        for row in table("results/oracle.csv") + table("results/extra.csv"):
            shape = G if row["k"] == "2" else costs(examples(int(row["k"])))
            word_audit(shape, row)
            if row["k"] == "2" and int(row["B"]) in (64, 256, 1024, 4096):
                B = int(row["B"])
                with np.load(f"data/proof_k2_B{B}.npz") as z:
                    r = verify(G, B, z)
                    self.assertEqual(r["word"], row["word"])
                    if B == 64:
                        bad = dict(z)
                        bad["h"] = bad["h"].copy()
                        bad["h"][r["start"]] += 1
                        self.assertRaises(AssertionError, verify, G, B, bad)

    def test_resource(self):
        for row in table("results/vector.csv"):
            B = int(row["B"])
            w = row["word"]
            self.assertEqual(F(w.count("1"), len(w)), F(row["rate"]))
            for (c, d), prefix in zip(ranges(w), "xy"):
                self.assertEqual(c, int(row[prefix + "cap"]))
                self.assertLessEqual(c, 7 * B)
                self.assertEqual(d, int(row[prefix + "discard"]))
            if B in (8, 32, 80):
                with np.load(f"data/vector_B{B}.npz") as z:
                    r = verify(state_graph(B), 0, z)
                    self.assertEqual(r["word"], row["word"])
            if B == 1:
                self.assertEqual(karp_from_all(state_graph(B), 0), F(row["rate"]))

    def test_uncompressed_small_graph(self):
        # Independently check Karp on a separate 2-history graph with two nontrivial rates.
        G = dict(dest=np.array([[0, 1], [0, 1]]), f=np.array([[-2, 3], [-1, 2]]))
        self.assertEqual(karp_from_all(G, 2), 0)
        self.assertEqual(karp_from_all(G, 3), F(1, 3))

    def test_symbolic(self):
        s, g, L = sy.symbols("s g L", positive=True)
        self.assertEqual(
            sy.limit(
                (sy.Rational(3, 2) * s + 10)
                * ((s + g) / (2 * s + g) - sy.Rational(1, 2)),
                s,
                sy.oo,
            ),
            3 * g / 8,
        )
        V = sy.Matrix([[-5, 7, -2], [-7, 5, 2], [1, 1, 1]])
        self.assertEqual(V.inv() * sy.Matrix([0, 0, 1]), sy.ones(3, 1) / 3)
        a, d, _ = plants()
        data = json.loads(Path("results/algebra.json").read_text())
        self.assertEqual(data["A"], a.tolist())
        self.assertEqual(data["det_integer"], [int(sy.Matrix(x).det()) for x in a])
        mats = [sy.Matrix(v) for v in a]
        check = []
        for w in data["word_basis"]:
            M = sy.eye(6)
            for z in w:
                M = (mats[int(z)] * M) % 1009
            check.append(list(M))
        self.assertNotEqual(sy.Matrix(check).det(method="domain-ge") % 1009, 0)

    def test_lift_and_game(self):
        for j in (1, 8, 17, 100):
            self.assertGreater(lifted(j)["lifted_witness_length"], 0)
        self.assertEqual(list(experiment(2, 256))[-1][2:], (255, 128))
        self.assertEqual(list(experiment(3, 256))[-1][2:], (128, 128))
        for values in itertools.product(range(4), repeat=4):
            self.assertEqual(
                max(min(int(x != y) + values[y] for y in range(4)) for x in range(4)),
                min(max(values), 1 + min(values)),
            )

    def test_raw(self):
        with np.load("data/positive.npz") as a:
            d = table("data/positive.csv")
            self.assertEqual(len(d), 2240)
            for j, r in enumerate(d):
                s = r["s"]
                k = j % 320
                u, v = divmod(k, 64)
                y = np.unpackbits(a["phase" + s][u, v])
                last = np.r_[0, y[:-1]]
                x = a["x"][u, v] if u != 4 else 1 - last
                self.assertAlmostEqual((x != y).mean(), float(r["edit"]))
                self.assertLessEqual(float(r["log_draw"]), int(s) * 1.5 + 10)
                self.assertTrue(np.all((y != last) <= a["b" + s]))
                self.assertAlmostEqual(float(r["log_peak"]), a["measures" + s][0, k])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    unittest.main(verbosity=2)
