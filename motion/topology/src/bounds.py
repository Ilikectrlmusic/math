"""Quantities are normalized by h for velocity, D for unit pilot width."""

from fractions import Fraction as F


def base(q):
    return (1 - q) / (1 + q)


def tree_loss(q, diameter):
    """Size of the strict reduction as a fraction of static diameter."""
    r = (diameter + 1) // 2
    if diameter == 1:
        return 1 - base(q)
    if diameter % 2:
        return 2 * q**r / (1 + q + 2 * q**r)
    return q**r / (1 + q**r)


def width(q, diameter):
    return base(q) * (1 - tree_loss(q, diameter))


def ratio(q, G):
    one = 1 + 0 * G
    return (one + one / max(one, 2 * G)) / 4


def tree_ratio(q, d):
    return ratio(q, width(q, d))


def path(n):
    return [(i, i + 1) for i in range(n - 1)]


def central(n):
    return sorted(range(n), key=lambda i: abs(i - (n - 1) / 2))


def profile(q, n):
    j = (n + 1) // 2
    return [(int(i < j), q) for i in range(n)]
