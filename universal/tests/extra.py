from .check import table
import unittest
from src.unordered import solve
from src.vector import ranges, state_graph
from src.phase_graph import costs, examples
from src.oracle import verify
from fractions import Fraction as F
import numpy as np


class More(unittest.TestCase):
    def test_bracket(self):
        G = costs(examples(2))
        for row in table("results/enclosures.csv"):
            B = int(row["B"])
            self.assertLessEqual(F(row["lower"]), F(row["upper"]))
            w = row["safe_word"]
            self.assertEqual(F(w.count("0"), len(w)), F(row["upper"]))
            if row["model"] == "ring":
                seq = (w * (8 // len(w) + 1))[-8:] + w
                raw = [
                    G["orig"].get(seq[i : i + 9], 3) + 15 * (2 * int(b) - 1)
                    for i, b in enumerate(w)
                ]
                self.assertLessEqual(sum(raw), 0)
                q = 0
                for f in raw + raw:
                    q = max(0, q + f)
                    self.assertLessEqual(q, B - 24)
                if B == 4096:
                    with np.load("data/proof_k2_B4072.npz") as z:
                        self.assertEqual(verify(G, 4072, z)["word"], w)
            else:
                for cap, discard in ranges(w):
                    self.assertLessEqual(cap, 7 * B - 5)
                if B == 80:
                    with np.load("data/vector_B80_less5.npz") as z:
                        self.assertEqual(verify(state_graph(80, 5), 0, z)["word"], w)

    def test_tiny_game(self):
        # Exhaustive minimax on binary trees for comparison with vectorized induction.
        def rec(prev, q, L, B, n):
            if n == 0:
                return 0
            score = []
            for b in [0, 1]:
                nq = max(0, q + (2 * b - 1 if prev == b else L))
                if nq <= B:
                    score.append((b, rec(b, nq, L, B, n - 1)))
            return max(min([v + (x != b) for b, v in score] + [100000]) for x in (0, 1))

        for L in [2, 3]:
            for row in solve(L, 9, 8):
                self.assertEqual(row["edits"], rec(0, 0, L, row["B"], 8))


if __name__ == "__main__":
    unittest.main(verbosity=2)
