"""Checks intentionally use a path distinct from the optimized solver whenever possible."""

import unittest, csv, json
from pathlib import Path
import mpmath as mp
from experiments.network import *
from src.restart import calendar, projection_moment, reflected
from src.private import pack


class TestControl(unittest.TestCase):
    def setUp(self):
        self.cfg = json.loads(Path("configs/experiment.json").read_text())
        self.z = [plant(p)[0] for p in self.cfg["spectrum"][:5]]

    def test_similarity(self):
        for p in np.linspace(0.28, 0.46, 201):
            z, H = plant(p)
            for A, F0 in zip([z.A, z.A.T], frames(p)):
                np.testing.assert_allclose(F0 @ H, H @ A, atol=5.0e-13, rtol=0.0)

    def test_window_word(self):
        rng = np.random.default_rng(927)
        for z in self.z:
            w = rng.integers(0, 2, size=90)
            for i in range(0, 60, 3):
                x = w[i : i + 12]
                sys = np.eye(2)
                for a in x:
                    sys = (z.A.T if a else z.A) @ sys
                f = np.diff(x, prepend=(0 if i == 0 else w[i - 1])) != 0
                R = reflected(f, z)
                self.assertAlmostEqual(norm2(R), np.linalg.norm(sys, 2), places=10)
                val, W = projection_moment(z, f)
                N = R / z.R ** int(sum(f)) / z.m ** (12 - int(sum(f)))
                self.assertAlmostEqual(val, z.w @ N @ z.w, places=11)
                self.assertGreaterEqual(log(norm2(N)) + 1.0e-12, z.L * W)

    def test_certificate(self):
        mp.mp.dps = 65
        num = lambda a: mp.mpf(a.numerator) / a.denominator
        for fn, lo, hi in [("low", ".0011", ".28"), ("high", ".28", ".46")]:
            with open("data/" + fn + ".csv") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(F(rows[0]["l"]), F(lo))
            self.assertEqual(F(rows[-1]["r"]), F(hi))
            self.assertTrue(all(a["r"] == b["l"] for a, b in zip(rows, rows[1:])))
        I = mp.eye(2)

        def hold_(p, h):
            # evaluate by exponentiating a three-dimensional augmented generator
            E = mp.expm(mp.matrix([[0, 1, 0], [0, -1, -p], [0, 0, 0]]) * h)
            return (E * mp.matrix([[1, 0], [0, 1], [1, 0]]))[:2, :]

        for row in rows[::7] + [rows[-1]]:
            for key in ["l", "r"]:
                p = num(F(row[key]))
                X = hold_(p, 2)
                Y = hold_(p, 8)
                F1 = X * Y * Y * X
                F2 = Y * X * X * Y
                m = max(mp.eig(F1, left=False, right=False))
                R = mp.sqrt(max(mp.eig(F1 * F2, left=False, right=False)))
                q = mp.log(mp.mpf(".98") / m) / mp.log(R / m)
                for k, t in [("q", q), ("m", m), ("R", R)]:
                    self.assertTrue(int(row[k + "_lo"]) <= t * 10**20 <= int(row[k + "_hi"]))

    def test_calendar(self):
        mean = designs()[8]
        for i in [0, 1, 3, 763, 2**62 - 111]:
            for n in (1, 2, 33, 1024):
                self.assertLess(abs(sum(locks(mean, k) for k in range(i, i + n)) - n * mean), 2)
        x = np.random.default_rng(88).integers(0, 2, size=10000)
        for k in ("vote", "last"):
            y = calendar(x, 8, mean, k)
            for i, s, r in plan(len(x), 8, mean):
                if i + s + r <= len(x):
                    self.assertLessEqual(
                        (1 + (k == "vote")) * sum(x[i : i + s + r] != y[i : i + s + r]), r
                    )

    def test_mechanical_energy(self):
        q = energy_mats(self.cfg["spectrum"])
        self.assertTrue(np.all(np.linalg.eigvalsh(q) > 0))

    def test_roll(self):
        x = np.random.default_rng(42).integers(0, 2, size=(3, 114))
        y = rolling(x, self.z, 0.98)
        for z in self.z:
            for line in y:
                X = np.empty((0, 2, 2))
                for b in line:
                    P = z.P.T if b else z.P
                    X = (z.A.T if b else z.A) @ np.concatenate([X, np.eye(2)[None]]) / 0.98
                    for q in [X, P @ X]:
                        self.assertLessEqual(
                            np.linalg.norm(q, axis=(-2, -1), ord=2).max(), 1.5 * z.C + 1.0e-12
                        )

    def test_counterexample(self):
        rec = json.loads(Path("results/witness.json").read_text())
        x = np.array([[int(k) for k in rec["request"]]])
        mean = designs()[rec["s"]]
        for field in ["guarded", "dropped"]:
            y = np.array([[int(k) for k in rec[field]]])
            m = validate(x, y, self.z, 0.98, rec["s"], mean)
            self.assertTrue((m[2] > 1) == (field == "dropped"))
            self.assertLessEqual(max(m[:2]), 1.0)

    def test_trajectory(self):
        for a in ["seed", "validation"]:
            d = np.load("data/" + a + ".npz")
            x = d["requests"].reshape(-1, 768)
            stats = pd.read_csv("data/" + a + ".csv")
            for key in self.cfg["calendars"]:
                y = np.unpackbits(d[key + "_phase"], axis=1)
                np.testing.assert_allclose(
                    (y != x).mean(axis=1), stats[stats.policy == key].edit, atol=1.0e-13
                )
            self.assertLess(pd.read_csv("results/" + a + "_ode.csv").relative_max.max(), 1.0e-9)

    def test_private_cylinders(self):
        for lengths in [[1, 2, 3, 3], [2] * 4, [0]]:
            hits = np.zeros(2 ** max(lengths))
            for b, (j, finish) in zip(lengths, pack(lengths)):
                hits[j :: 2**b] += 1
            self.assertTrue(finish and (hits == 1).all())


if __name__ == "__main__":
    unittest.main()
