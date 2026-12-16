"""An independent second derivative enclosure in a neighborhood of the service minimizer."""

from src.enclose import *
from src.interval import exponential
from pathlib import Path
import json


class Second:
    def __init__(self, v, d=box(0), e=box(0)):
        self.v, self.d, self.e = box(v), d, e

    def __add__(x, y):
        return Second(x.v + y.v, x.d + y.d, x.e + y.e)

    def __sub__(x, y):
        return Second(x.v - y.v, x.d - y.d, x.e - y.e)

    def __mul__(x, y):
        return Second(x.v * y.v, x.d * y.v + x.v * y.d, x.e * y.v + 2 * x.d * y.d + x.v * y.e)

    def sqrt(x):
        z = sqrtbox(x.v)
        d = div(x.d, 2 * z)
        return Second(z, d, div(x.e - 2 * d * d, 2 * z))

    def log(x):
        z = lg(x.v)
        d = div(x.d, x.v)
        return Second(z, d, div(x.e, x.v) - d * d)

    def __truediv__(x, y):
        z = div(x.v, y.v)
        d = div(x.d - z * y.d, y.v)
        return Second(z, d, div(x.e - z * y.e - 2 * d * y.d, y.v))


def evaluate(l, r):
    p = Second(bounds(l, r), box(1))
    one = Second(1)

    def allgaps(gaps):
        a, b, c, d = one, Second(0), Second(0), one
        for h in gaps:
            e = Second(exponential(h))
            s = one - e
            t = one - p * (Second(h) - s)
            a, b, c, d = t * a + s * c, t * b + s * d, e * c - p * s * a, e * d - p * s * b
        return a + d, a * d - b * c

    two = Second(2)
    four = Second(4)
    t, det = allgaps(X)
    z, _ = allgaps(X + Y)
    a = t / two
    chi = a * a - det
    d2 = (z - t * t + two * det) / four
    lm = (a + chi.sqrt()).log()
    lr = ((chi + d2).sqrt() + (a * a + d2).sqrt()).log()
    return (Second(G).log() - lm) / (lr - lm)


def run():
    info = json.loads(Path("results/certified.json").read_text())
    lo, hi = F(".38716"), F(".38717")
    assert lo < F(info["active"][0]) < F(info["active"][1]) < hi
    rows = []
    for i in range(20):
        x = lo + (hi - lo) * i / 20
        y = x + (hi - lo) / 20
        z = evaluate(x, y).e
        assert z.lo > 0
        rows.append([str(x), str(y), z.lo, z.hi])
    Path("results/curvature.json").write_text(json.dumps(dict(scale=S, rows=rows), indent=2))
    print("q curvature", min(t[2] for t in rows) / S, max(t[3] for t in rows) / S)


if __name__ == "__main__":
    run()
