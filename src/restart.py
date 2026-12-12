"""Scalar and multimode uniform bounds. No request forecasts required by the causal branch."""

from dataclasses import dataclass
from math import log, sqrt, exp, floor, ceil, expm1
from fractions import Fraction
import numpy as np


def hold(h, p):
    c = -np.expm1(-h)
    return np.array([[1 - p * (h - c), c], [-p * c, np.exp(-h)]])


def frames(p, short=2.0, long=8.0):
    x, y = hold(short, p), hold(long, p)
    return np.stack([x @ y @ y @ x, y @ x @ x @ y])


@dataclass(frozen=True)
class Pair:
    a: float
    b: float
    c: float

    def __post_init__(self):
        if not (self.b > self.c > 0 and self.a > self.u):
            raise ValueError("outside the strict pair class")

    @property
    def beta(self):
        return (self.b + self.c) / 2

    @property
    def u(self):
        return sqrt(self.b * self.c)

    @property
    def m(self):
        return self.a + self.u

    @property
    def R(self):
        return self.beta + sqrt(self.a**2 + ((self.b - self.c) / 2) ** 2)

    @property
    def C(self):
        return self.beta / self.u

    @property
    def t(self):
        return sqrt(self.b / self.c)

    @property
    def lam(self):
        return (self.a - self.u) / self.m

    @property
    def tau(self):
        return self.lam * (self.m / self.R) ** 2

    @property
    def h(self):
        return log(self.R / self.m)

    @property
    def D(self):
        return (1 + self.C * self.a / (self.R - self.beta)) / 2

    @property
    def L(self):
        return log(self.D)

    @property
    def A(self):
        return np.array([[self.a, self.c], [self.b, self.a]])

    @property
    def w(self):
        x = np.array([self.a, self.R - self.c])
        return x / np.linalg.norm(x)

    @property
    def P(self):
        return (self.A - (self.a - self.u) * np.eye(2)) / (2 * self.u)

    @property
    def V(self):
        return self.A[:, ::-1] / self.R

    @property
    def margin(self):
        return self.b + self.c + self.u - self.a

    def weight(self, g):
        return log(g / self.m) / self.h

    def factor(self, s):
        return self.D + (1 - self.D) * (-self.tau) ** s

    def norm_change(self):
        return self.C * (1 + 2 * self.C)


def plant(p, short=2.0, long=8.0):
    """Return canonical pair and change of basis (physical = H canonical)."""
    F, G = frames(p, short, long)
    a = np.trace(F) / 2
    D = np.linalg.det(F)
    d2 = (np.trace(F @ G) - 4 * a * a + 2 * D) / 4
    if not (a > 0 and 0 < D < a * a and d2 > 0):
        raise ValueError("not in region")
    d = sqrt(d2)
    beta = sqrt(a * a - D + d2)
    u = (F + G) / 2 + (beta - a) * np.eye(2)
    e = u[:, np.argmax(np.linalg.norm(u, axis=0))]
    f = (F - G) @ e / (2 * d)
    basis = np.column_stack([e - f, e + f])
    return Pair(a, beta + d, beta - d), basis / np.linalg.norm(basis)


def logcap_lower(pair, burst, g, budget, eta):
    """Finite excess in weighted cost nu*c, nu=1 causal, nu=2 offline."""
    alpha = log(burst.R) - eta
    beta = eta - log(burst.m)
    assert alpha > 0 and beta > 0 and budget >= 0
    M = budget / alpha
    F = M / (-expm1(M * log(pair.tau))) if M else -1 / log(pair.tau)
    kappa = (beta / alpha) * pair.lam / ((1 - pair.lam) * (1 - pair.tau))
    return pair.weight(g) * pair.L / (pair.h * (F + kappa) + pair.L)


def oracle(pairs, g, s, denom=4096):
    """Floating evaluator. Exact paper certificates are computed separately."""
    assert g < 1 and max(z.m for z in pairs) < g < max(z.R for z in pairs)
    theta = min(z.weight(g) for z in pairs)
    r0 = floor(s * (1 - theta) / theta) - 2
    if any(z.margin < 0 for z in pairs):
        raise ValueError("not in the cone region")
    b = max((s * log(z.R / g) + log(z.factor(s))) / log(g / z.m) for z in pairs)
    return Fraction(ceil(b * denom), denom), r0


def locks(mean, period):
    """Even lock count. Any consecutive segment differs from its mean by <2."""
    k = mean.numerator
    d = 2 * mean.denominator
    return 2 * (((period + 1) * k) // d - (period * k) // d)


def plan(n, free, mean):
    t = j = 0
    while t < n:
        r = locks(mean, j)
        yield t, free, r
        j += 1
        t += free + r


def calendar(x, free, mean, kind="last"):
    """The final free position may vote with the forced positions in offline mode."""
    y = np.asarray(x, dtype=np.int8).copy()
    assert free >= 1
    for t, s, r in plan(len(y), free, mean):
        t0 = t + s - 1
        if t0 >= len(y):
            break
        if kind == "last":
            q = y[t0]
        elif kind == "vote":
            pool = y[t0 : t0 + r + 1]
            q = int(2 * int(pool.sum()) > len(pool))
        elif kind == "fixed":
            q = 0
        else:
            raise ValueError(kind)
        y[t0 : t0 + r + 1] = q
    return y


def rate_log_upper(z, g, s):
    # Boundary factors: initial partial, aligned run of full blocks and final partial.
    return log(2 * z.C**3) + 4 * log(g / z.m) + s * max(0.0, log(z.R / g))


def cost_achieved(theta, s, r):
    return theta - s / (s + float(r))


def exponent_constants(active, burst, g):
    theta = active.weight(g)
    c = theta * active.L / active.h
    return c * log(burst.R / g), c * log(burst.R)


def projection_moment(pair, flags):
    """Independent sum over expansions of repeat runs; input alphabet is the change flags."""
    from itertools import groupby

    trials = [(1.0, 0, 1.0, 0.0, False)]
    for bit, group in groupby(flags):
        length = len(list(group))
        if bit:
            trials = [(p, d + length, x, W, P) for p, d, x, W, P in trials]
            continue
        nxt = []
        for prob, d, x, W, P in trials:
            skip = pair.lam**length
            if skip:
                nxt.append((prob * skip, d, x, W, P))
            keep = pair.factor(d) if P else pair.D
            nxt.append((prob * (1 - skip), 0, x * keep, W + 1 - pair.tau**d, True))
        trials = nxt
    return sum(t[0] * t[2] for t in trials), sum(t[0] * t[3] for t in trials)


def reflected(flags, z):
    M = np.eye(2)
    for b in flags:
        M = (z.A[:, ::-1] if b else z.A) @ M
    return M
