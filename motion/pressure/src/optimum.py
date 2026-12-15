"""Generate numerical candidates only. Rational certificates are checked elsewhere."""

from mpmath import mp
from fractions import Fraction as F
from pathlib import Path
import json, csv

mp.dps = 85


class Model:
    def __init__(self, w):
        self.w = w = mp.mpf(w)
        self.q = q = 1 / (w * w + 1)
        self.D = (1 - q) / (1 + q)
        self.J = 2 / (1 - q)
        self.S = 4 * w * w / (w * w + 2 * w - 1)
        self.Z = self.S / 2 - 1

    def P(self, d):
        return 2 * self.J * d * (1 - d) / (1 + d)

    def N(self, d):
        return -2 * self.J * self.q * d * (1 + d) / (1 - d)

    def dP(self, c, d):
        return 2 + 2 * self.J * c * (2 / (1 + d) ** 2 - 1)

    def dN(self, c, d):
        return 2 - 2 * self.J * self.q * c * (2 / (1 - d) ** 2 - 1)

    def I(self, c, v):
        return 2 + self.J * (c - self.q * v)

    def Am(self, c, v, a):
        return 4 * a + self.P(a) * c + self.N(a) * v

    def mix(self, c, v):
        D, q = self.D, self.q
        z = v * q
        r = (
            max(
                q,
                z
                / (
                    mp.sqrt(z * ((1 - q) ** 2 + z * (1 - 2 * q)) + z * z * q * q)
                    + z * q
                ),
            )
            if v
            else q
        )
        b = (1 - r) / (1 + r)
        m = (2 * (D - b) + v * (self.P(D) - self.N(b))) / (D + b)
        t = 2 * self.J * q * c
        a = min(D, max(0, 1 - mp.sqrt(2 * t / (2 + m + t))))
        f = (b + a) / (D + b)
        val = 2 * (D + a) + self.P(D) * v + self.N(a) * c + (a - D) * m
        dc = self.N(a)
        dv = f * self.P(D) + (1 - f) * self.N(b)
        return m, a, b, f, val, dc, dv

    def amax(self, c, v, steps=92):
        left, right = mp.mpf(0), self.D
        if self.dP(c, right) + self.dN(v, right) >= 0:
            return right
        for _ in range(steps):
            a = (left + right) / 2
            if self.dP(c, a) + self.dN(v, a) >= 0:
                left = a
            else:
                right = a
        return (left + right) / 2

    def candidate(self):
        # Initial approximation from successive bisections. Never rely on
        # monotonicity or the active set for the reported optimality bound.
        low, high = mp.mpf(0), self.Z
        for _ in range(41):
            delta = (low + high) / 2
            v = self.Z - delta
            x, y = v, self.Z
            for _ in range(45):
                c = (x + y) / 2
                if self.I(c, v) < self.mix(c, v)[4]:
                    x = c
                else:
                    y = c
            c = (x + y) / 2
            m, a, b, f, B, dc, dv = self.mix(c, v)
            d = self.amax(c, v, 52)
            if dv + self.q * dc < 0 or self.Am(c, v, d) > self.I(c, v):
                high = delta
            else:
                low = delta

        def eq(c, v):
            return self.I(c, v) - self.mix(c, v)[4]

        def grad(c, v):
            dc, dv = self.mix(c, v)[-2:]
            return dv + self.q * dc

        if abs(grad(c, v)) < abs(self.Am(c, v, d) - self.I(c, v)):
            regime = "IB"
            c, v = mp.findroot((eq, grad), (c, v), tol=mp.mpf("1e-69"))
            d = self.amax(c, v, 246)
        elif d == self.D:
            regime = "IAB-D"
            c, v = mp.findroot(
                (eq, lambda c, v: self.I(c, v) - self.Am(c, v, self.D)),
                (c, v),
                tol=mp.mpf("1e-69"),
            )
            d = self.D
        else:
            regime = "IAB"
            c, v, d = mp.findroot(
                (
                    lambda c, v, d: eq(c, v),
                    lambda c, v, d: self.I(c, v) - self.Am(c, v, d),
                    lambda c, v, d: self.dP(c, d) + self.dN(v, d),
                ),
                (c, v, d),
                tol=mp.mpf("1e-69"),
            )
        m, a, b, f, B, dc, dv = self.mix(c, v)
        y = max(m, self.dP(c, d))
        # Tolerate only tiny negatives arising from the high precision solve.
        if regime == "IB":
            weights = [-dc / (self.J - dc), mp.mpf(0), self.J / (self.J - dc)]
        else:
            weights = list(
                mp.lu_solve(
                    mp.matrix(
                        [
                            [self.J, self.P(d), dc],
                            [-self.J * self.q, self.N(d), dv],
                            [1, 1, 1],
                        ]
                    ),
                    mp.matrix([0, 0, 1]),
                )
            )
        assert min(weights) > -mp.mpf("1e-55"), (regime, self.w, weights)
        assert 0 < v < c < self.Z and y >= m

        def maxim(dy, z, sgn):
            t = 2 * self.J * z * (1 if sgn > 0 else self.q)
            if sgn > 0:
                root = self.D if dy + t <= 2 else mp.sqrt(2 * t / (dy + t - 2)) - 1
            else:
                root = 1 - mp.sqrt(2 * t / (2 + dy + t))
            return min(self.D, max(0, root))

        digits = 57

        def toint(x):
            return int(mp.floor(x * 10**digits))

        # All following decimal data are integers in units of 10**(-digits).
        row = dict(scale=digits, regime=regime)
        for k, x in dict(
            c=c, v=v, yplus=y, yminus=m, d=d, a=a, b=b, muI=weights[0], muA=weights[1]
        ).items():
            row[k] = toint(x)
        for k, dy in (("h", y), ("l", m)):
            for name, z in [("c", c), ("v", v)]:
                for sgn, w0 in [(1, "p"), (-1, "n")]:
                    row[k + name + w0] = toint(maxim(dy, z, sgn))
        return row


def generate():
    from decimal import Decimal

    vals = [
        "2.00001",
        "2.0001",
        "2.001",
        "2.005",
        "2.01",
        "2.025",
        "2.05",
        "2.1",
        "2.15",
        "2.2",
        "2.25",
        "2.3",
        "2.4",
        "2.5",
        "2.6",
        "2.7",
        "2.8",
        "2.9",
        "3",
        "3.2",
        "3.4",
        "3.5",
        "3.6",
        "3.7",
        "3.8",
        "3.9",
        "4",
        "4.1",
        "4.2",
        "4.3",
        "4.4",
        "4.5",
        "4.6",
        "4.7",
        "4.8",
        "4.9",
        "5",
        "5.5",
        "6",
        "7",
        "8",
        "9",
        "10",
        "12",
        "15",
        "20",
        "30",
        "50",
        "80",
        "100",
        "200",
        "500",
        "1000",
        "10000",
        "100000",
    ]
    out = {}
    for w in vals:
        m = Model(w)
        row = m.candidate()
        out[w] = row
        print(w, row["regime"], flush=True)
    Path("results/candidates.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    generate()
