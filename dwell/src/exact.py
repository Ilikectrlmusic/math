"""Rational constants and the exact two-dwell response envelope. No numerical solver."""
from fractions import Fraction as F
from math import isqrt
from dataclasses import dataclass


@dataclass(frozen=True)
class Constants:
    L: int
    q: F
    r: F
    Z: F
    S: F
    ym: F
    yp: F

    @classmethod
    def make(cls, L):
        L = int(L)
        assert L > 3
        q = F(1, L)
        if L <= 5:
            Z = (1 - 3*q) / (3 - q)
            r = q
        else:
            w = isqrt(L-1)
            if w*w != L-1:
                raise ValueError("rational constants require square L-1 above L=5")
            Z = F((w-1)**2, w*w+2*w-1)
            r = q / (q+(1-q)/(w-1))
        S = 2+2*Z
        ym = 2+(4*q*Z-S)/(1-q)
        return cls(L, q, r, Z, S, ym, ym+S)


def line(q, branch, p):
    """Return a,b,c such that each supporting plane is a*y + b + c*z."""
    return p, 2*(1-p)*(1 if branch=='A' else -1), 4*p*(1-p)*(1 if branch=='A' else q)/(1-q)


def value(q, z, y, branch, p):
    a, b, c = line(q, branch, p)
    return a*y+b+c*z


def maxima(q, z, y):
    """Envelope value with exact locations for both branches. Inputs are rational."""
    if z < 0:
        raise ValueError("z negative")
    for branch, w, offset, lower, upper in [('A', F(1), 2, q, F(1)), ('B', q, -2, F(1), 1/q)]:
        if z == 0:
            p = upper if y >= offset else lower
        else:
            p = max(lower, min(upper, F(1,2)+(y-offset)*(1-q)/(8*w*z)))
        yield value(q, z, y, branch, p), branch, p


def H(q, z, y):
    return max(maxima(q, z, y))[0]


def case_id(L, d, common, bit):
    return f"L{L}_d{d}_{'common' if common else 'free'}_{'bit' if bit else 'real'}"


def finite_peak(q, d, M):
    """General necessary value; exact under the stated pilot criterion. M=None is real."""
    S0 = 8*(1-q)/(3-q)
    if M is None:
        R = (1+q)/(1-q)
    else:
        assert M >= 2
        R = (1+q)*(1-q**(M//2))/(1-q)+(M % 2)*q**(M//2)
    Omega = (3-q)/(1+q)
    phi = (R+1+2*(q**(1-d)-1)/(1-q))/(R-1)
    return max(F(2), S0*Omega*phi/(1+Omega*phi))

