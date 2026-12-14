"""Star-shaped synchronization tube. The center sends one scalar."""

from fractions import Fraction as F


def setup(q):
    half = F(1, 2) if isinstance(q, F) else 0.5
    G = max(half, (1 - q) / (1 + q) ** 2)
    z = (2 * G - 1) / (2 * G + 1)
    return G, 2 * z / (1 - q)


def family(q, p, a):
    return (max(q, (a - 1) / p), min(1, (a + 1) / p)) if p else (q, 1)
