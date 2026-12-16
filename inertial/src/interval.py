"""Outward rounded fixed-point intervals. All arithmetic bounds use Python integers."""

from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from itertools import product
from math import factorial
import numpy as np

S = 10**20


def floorq(x):
    return x.numerator // x.denominator


def ceilq(x):
    return -floorq(-x)


def rational(x):
    return Fraction(str(x))


@dataclass(frozen=True)
class Box:
    lo: int
    hi: int

    def __add__(self, other):
        other = box(other)
        return Box(self.lo + other.lo, self.hi + other.hi)

    __radd__ = __add__

    def __neg__(self):
        return Box(-self.hi, -self.lo)

    def __sub__(self, other):
        return self + (-box(other))

    def __rsub__(self, other):
        return box(other) + (-self)

    def __mul__(self, other):
        other = box(other)
        corners = [x * y for x, y in product((self.lo, self.hi), (other.lo, other.hi))]
        return Box(min(corners) // S, -((-max(corners)) // S))

    __rmul__ = __mul__


def bounds(low, high):
    return Box(floorq(rational(low) * S), ceilq(rational(high) * S))


def box(x):
    return x if isinstance(x, Box) else bounds(x, x)


@lru_cache(maxsize=None)
def exponential(h):
    """Enclose exp(-h) by successive odd/even Taylor partial sums."""
    h = rational(h)
    if h < 0:
        raise ValueError(h)
    term = total = Fraction(1)
    for k in range(1, 1000):
        term *= -h / k
        total += term
        if k % 2 and k > h and abs(term) < Fraction(1, S * 100):
            return bounds(total, total - term)
    raise ArithmeticError("Taylor enclosure did not finish")


def interval_mode(h_low, h_high, p):
    # For positive h, both s and h-s increase. Use this monotonicity before enclosing.
    ehi = exponential(h_low)
    elo = exponential(h_high)
    e = Box(elo.lo, ehi.hi)
    s = 1 - e
    loss = Box((box(h_low) - 1 + ehi).lo, (box(h_high) - 1 + elo).hi)
    return [[1 - p * loss, s], [-p * s, e]]


def mmult(a, b):
    return [[a[i][0] * b[0][j] + a[i][1] * b[1][j] for j in range(2)] for i in range(2)]


def interval_frame(gaps, relative, pbox):
    prod = [[box(1), box(0)], [box(0), box(1)]]
    for h in gaps:
        h = rational(h)
        prod = mmult(interval_mode(h * (1 - relative), h * (1 + relative), pbox), prod)
    return prod
