"""Two groups at unit distance; q is the low/high gain ratio."""


def power(q, k):
    return q ** (2**k - 1)


def gap(q, m, n):
    if m == 1:
        return None
    A = power(q, m - 1)
    B = power(q, n)
    return (B + q * A * (A - B) / (1 - A)) / (1 - B)


def value(q, m, n):
    if m > n:
        m, n = n, m
    d = (1 - q) / (1 + q)
    if m == 1:
        b = power(q, n)
        return d * (1 - q) * (1 - b) / (1 - q * b)
    return 1 / (1 / d + gap(q, m, n))
