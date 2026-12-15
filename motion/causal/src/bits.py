"""Finite-board implementation for the causal startup. No plant parameters.
All public calculations use rational numbers. Each packet is a signed integer.
"""

from fractions import Fraction as F
from functools import lru_cache
import causal as c


def dyadic(x, bits):
    s = 1 << bits
    return F(round(x * s), s)


def wire(x, bits):
    return dyadic(min(8, max(-8, x)), bits)


def fallback(n, bits):
    return n // 2 >= 2 and (1 << (n // 2)) - 1 >= bits


@lru_cache(None)
def constants(q, n, silent):
    D = (1 - q) / (1 + q)
    G = D if silent else c.peak(q, n)
    z = (2 * G - 1) / (2 * G + 1)
    p = 2 * z / (1 - q)
    return G, p, 4 * (1 - z)


def clip(x, a, b):
    return max(a, min(x, b))


class Board:
    def __init__(self, q, slopes, bits, mode="ordered"):
        self.mode = mode
        assert F(1, 5) <= q <= F(1, 3)
        self.bits = bits
        self.q = q
        self.G, self.p, self.scale = constants(q, len(slopes), False)
        self.s = [clip(wire(a, bits), q * self.p - 1, self.p + 1) for a in slopes]
        self.data = [c.slope_box(q, len(slopes), a) for a in self.s]
        cost, self.ids, self.first = c.start(q, [d[0] for d in self.data])
        assert cost <= self.G
        self.order = [self.data[i][:2] for i in self.ids]
        if self.mode == "economy":
            b, r = self.order[0]
            target = -self.p * self.data[self.ids[0]][2] / self.scale

            def passes(v):
                return all(
                    c.interval_allowed(self.order[1:], self.G, b + y * v)
                    for y in (r, 1)
                )

            if passes(target):
                self.first = target
            else:
                for _ in range(10):
                    v = (self.first + target) / 2
                    if passes(v):
                        self.first = v
                    else:
                        target = v
        self.bounds = None
        self.j = 0

    def move(self):
        j = self.j
        i = self.ids[j]
        if not j:
            self.v = self.first
        elif self.mode in ("nearest", "economy"):
            target = -self.p * self.data[i][2] / self.scale
            self.v = c.nearest(
                self.bounds, *self.order[j], self.order[j + 1 :], self.G, target
            )
        else:
            self.v = c.lock(self.bounds, *self.order[j], self.order[j + 1 :], self.G)
        return i, self.scale * self.v / self.data[i][2]

    def accept(self, y):
        # Project the rounded value, NOT the gain, into the predicted segment.
        b, r = self.order[self.j]
        v = self.v
        self.y = clip(wire(y, self.bits), b + min(v, r * v), b + max(v, r * v))
        self.bounds = (
            c.update(self.bounds, self.y, self.G)
            if self.j
            else (self.y - self.G, self.y)
        )
        assert self.bounds[0] <= self.bounds[1]
        self.j += 1

    def reveal(self, slope, nominal=False):
        b, r = self.order[self.j]
        y = (
            b + (r + 1) * self.v / 2
            if nominal
            else b + (slope - self.s[self.ids[self.j]]) / self.scale
        )
        self.accept(y)


def local(q, p, a):
    s = clip(a, q * p - 1, p + 1)
    lo = max(q, (s - 1) / p) if p else q
    hi = min(1, (s + 1) / p) if p else 1
    return ((1 + q) * p - 2 * s) * 2 / (lo + hi)
