"""Directed fixed-point interval bounds (unit = 1e-20), Bernstein polynomials and first jets."""

from fractions import Fraction as F
from math import isqrt
from functools import lru_cache
from src.interval import S, Box, box, bounds, mmult, interval_mode
from src.poly import polynomial, bernstein, scale, add, mul


def sqrtbox(x):
    assert x.lo >= 0
    return Box(isqrt(x.lo * S), isqrt(x.hi * S) + 1)


def div(x, y):
    assert y.lo > 0
    return x * Box(S * S // y.hi, (S * S + y.lo - 1) // y.lo)


def power(x, n):
    assert x.lo > 0
    r = box(1)
    while n:
        if n & 1:
            r = r * x
        x = x * x
        n //= 2
    return r


def series(v):
    # log(v/S), v rational in [S,2S]; atanh argument in [0,1/3].
    t = F(v - S, v + S)
    x = box(t)
    u = x * x
    y = x
    for k in range(1, 26):
        x = x * u
        y = y + x * F(1, 2 * k + 1)
    return 2 * y + Box(0, 1)  # 2*(1/3)^53 / (53*(1-1/9)) < 1/S


LOG2 = series(2 * S)


@lru_cache(maxsize=40000)
def logpt(v):
    assert v > 0
    j = 0
    while v < S:
        v *= 2
        j -= 1
    while v > 2 * S:
        v = F(v, 2)
        j += 1
    return series(v) + j * LOG2


def lg(x):
    return Box(logpt(x.lo).lo, logpt(x.hi).hi)


class Jet:
    def __init__(self, v, d):
        self.v, self.d = v, d

    def __add__(self, r):
        return Jet(self.v + r.v, self.d + r.d)

    def __sub__(self, r):
        return Jet(self.v - r.v, self.d - r.d)

    def __truediv__(self, r):
        z = div(self.v, r.v)
        return Jet(z, div(self.d - z * r.d, r.v))

    def __mul__(self, r):
        return Jet(self.v * r.v, self.d * r.v + self.v * r.d)

    def sqrt(self):
        s = sqrtbox(self.v)
        return Jet(s, div(self.d, 2 * s))

    def log(self):
        return Jet(lg(self.v), div(self.d, self.v))


X = tuple(map(F, [2, 8, 8, 2]))
Y = X[2:] + X[:2]
G = F("0.98")
LO = F(".28")
HI = F(".46")


def polys(lower, upper):
    t, d = polynomial(X, lower, upper)
    z, _ = polynomial(X + Y, lower, upper)
    a = scale(t, F(1, 2))
    aa = mul(a, a)
    chi = add(aa, scale(d, -1))
    dd = scale(add(z, add(scale(aa, -4), scale(d, 2))), F(1, 4))
    f = [a, d, chi, add(chi, dd), add(aa, dd), dd]
    der = (
        [[v * F(i, upper - lower) for i, v in enumerate(x) if i] for x in f]
        if upper > lower
        else [[box(0)] for _ in f]
    )
    return [bernstein(x) for x in f + der]


def split(pol):
    l = []
    r = []
    center = []
    for col in pol:
        arr = col[:]
        p = []
        q = []
        while True:
            p.append(arr[0])
            q.append(arr[-1])
            if len(arr) == 1:
                break
            arr = [(x + y) * F(1, 2) for x, y in zip(arr, arr[1:])]
        l.append(p)
        r.append(q[::-1])
        center.append([arr[0]])
    return l, r, center


def enclose(pol):
    z = [Box(min(x.lo for x in row), max(x.hi for x in row)) for row in pol]
    a, d, chi, beta2, U2, d0 = [Jet(v, w) for v, w in zip(z[:6], z[6:])]
    assert min(x.lo for x in z[:6]) > 0
    u = chi.sqrt()
    beta = beta2.sqrt()
    r = U2.sqrt()
    C = beta / u
    m = a + u
    R = beta + r
    rho = Jet(lg(box(G)), box(0)) - m.log()
    h = R.log() - m.log()
    q = rho / h
    assert rho.v.lo > 0
    D = (box(1) + div(C.v * a.v, r.v)) * F(1, 2)
    margin = u.v + 2 * beta.v - a.v
    assert margin.lo > 0
    return dict(
        m=m,
        R=R,
        q=q,
        rho=rho,
        h=h,
        D=D,
        C=C.v,
        margin=margin,
        det=d.v,
        lam=div(d.v, m.v * m.v),
        tau=div(d.v, R.v * R.v),
        chi=chi.v,
        d0=d0.v,
    )


def tightened(l, r, p, center):
    a = enclose(p)
    c = enclose(center)
    for k in ("m", "R", "q", "rho", "h"):
        z = a[k]
        b = c[k].v + z.d * bounds(-(r - l) / 2, (r - l) / 2)
        a[k] = Box(max(z.v.lo, b.lo), min(z.v.hi, b.hi))
    return a, c["q"].v.hi, c["R"].v.lo


def cap(M):
    (a, b), (c, d) = M
    sq = lambda x: max(x.hi, -x.lo) ** 2
    return (isqrt(sq(a + d) + sq(b - c)) + isqrt(sq(a - d) + sq(b + c)) + 3) // 2


def lowcells():
    out = []

    def prove(l, r, Q, j):
        upper = 0
        for gaps in (X, Y):
            T = Q
            for h in gaps:
                T = mmult(interval_mode(h, h, bounds(l, r)), T)
            # Both low-mode bases are involutions.
            upper = max(upper, cap(mmult(Q, T)))
        if upper < 98 * S // 100:
            out.append((str(l), str(r), j, upper))
            return
        assert j < 22
        mid = (l + r) / 2
        prove(l, mid, Q, j + 1)
        prove(mid, r, Q, j + 1)

    prove(F(".0011"), F(".15"), [[box(1), box(1)], [box(0), box(-1)]], 0)
    prove(F(".15"), LO, [[box(1), box(0)], [box(0), box(1)]], 0)
    return out
