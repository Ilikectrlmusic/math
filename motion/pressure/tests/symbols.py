"""Independent identities. No solver imports or decimal tolerances."""

import sympy as a
from sympy import factor as F

w, p, q, z, d, s, u, y = a.symbols("w p q z d s u y", positive=True)


def ck(expr):
    assert F(expr) == 0, F(expr)


def positive(expr, x):
    for poly in F(expr).as_numer_denom():
        aa = a.Poly(poly, x).all_coeffs()
        assert all(t >= 0 for t in aa) and aa[-1] > 0, aa


D = (1 - q) / (1 + q)
P = 2 * d + 4 * z / (1 - q) * d * (1 - d) / (1 + d)
N = 2 * d - 4 * q * z / (1 - q) * d * (1 + d) / (1 - d)
ck(P.diff(d, 2) + 16 * z / ((1 - q) * (1 + d) ** 3))
ck(N.diff(d, 2) + 16 * q * z / ((1 - q) * (1 - d) ** 3))
# Common and rare observation branches
Zs = 4 * (1 - q) / (3 - q) - 1
Xs = 2 * Zs / D
ck(2 + 4 * q * Zs / (1 - q) - (1 + Zs) / D - Xs)
ck((1 - 2 * q) * Xs - 4 * q * Zs - 2 * Zs * (1 - 3 * q) / (1 - q))
p0 = (1 - p) / (1 + p)
v = p**2 * (1 - q) ** 2 / (q * (1 - p) * (1 + p - 2 * p * q))
m = F((P.subs(d, D) - N.subs(d, p0)) / (D + p0))
ck(m.subs(p, q) - 2 * z / D)
ck((N.diff(d).subs(d, p0) + m).subs(z, v))
ck(
    F(v.diff(p))
    - 2 * p * (1 - q) ** 2 * (1 - p * q) / (q * (1 - p) ** 2 * (1 + p - 2 * p * q) ** 2)
)
F0 = -(1 - q) * p**4 - 2 * (1 - q) * p**3 + q * (1 - 2 * q) * p**2 + 2 * q * p - q**2
ck(F0.subs(p, q) - q**2 * (1 - q) ** 2 * (1 + q))
ck(P.diff(d).subs(d, p0) - 2 * (1 - z) - 2 * z * (2 * p + p * p - q) / (1 - q))
print("overlap factor", F((m - 2 * z * (2 * p + p * p - q) / (1 - q)).subs(z, v) / F0))
print("concavity at q", F(F0.diff(p, 2).subs(p, q)))
q0 = 1 / (1 + w * w)
r = (w - 1) / (w * w + w - 1)
D0 = D.subs(q, q0)
S = 4 * w * w / (w * w + 2 * w - 1)
Z = S / 2 - 1
X = 2 + 4 * q0 * Z / (1 - q0) - (1 + Z) / D0
E = (1 - r) / (1 + r)


def H(h):
    return F(h.subs({p: r, q: q0, z: Z}))


ck(X - 2 * (2 * w - 1) * (w * w - 2) / (w * w * (w * w + 2 * w - 1)))
ck(
    ((1 - 2 * q0) * X - 4 * q0 * Z).subs(w, s + 2)
    - 2
    * (s + 1)
    * (2 * s**4 + 15 * s**3 + 39 * s * s + 38 * s + 10)
    / ((2 + s) ** 2 * ((2 + s) ** 2 + 1) * ((2 + s) ** 2 + 2 * (2 + s) - 1))
)
ck(H(v) - Z)
ck(H(m) - X)
ck(H(P.subs(d, D) - D * m) - S / 2)
ck(H(N.subs(d, p0) + p0 * m) - S / 2)
ck(H(P.diff(d).subs(d, D) - m) - S / (2 * D0) + 2 * Z * (1 + q0))
ck(
    H(F0).subs(w, s + 2)
    - ((w**4 / ((w * w + 1) ** 2 * (w * w + w - 1) ** 4)).subs(w, s + 2))
    * (7 * s**4 + 52 * s**3 + 118 * s * s + 104 * s + 30)
)
positive((H(P.diff(d).subs(d, D)) - X).subs(w, 2 + s), s)
ck(4 * (1 - Z / (w - 1)) - S * (1 / (1 - q0) + r / (1 - r)))
print("line intersection, saturation, positivity OK")
# J tangent from its three supporting observations
alpha = 4 * q0 * D0 / (1 - q0)
k = 4 * D0 / (1 - q0)
i = 2 / (1 - q0)
bet = 4 * q0 * E / (r * (1 - q0))
b0 = F(r * (1 - q0) * (r - q0) / (1 - q0 * r))
ck(H(N.diff(z).subs(d, p0)) + bet)
ck(alpha + (E - D0) * (alpha + bet) / (D0 + E) - bet * (q0 + b0))
ck(
    b0.subs(w, s + 2)
    - s * (s + 1) * (s + 2) / ((s + 3) * (s * s + 4 * s + 5) * (s * s + 5 * s + 5))
)
T = F(S - 4 * D0 * (1 - Z))
ck(T - 4 * (w - 2) ** 2 * w * w / ((w * w + 2) * (w * w + 2 * w - 1)))
C = F(i * bet * b0 * T / ((i + bet) * (k - alpha * (q0 + b0))))
ck(a.limit(C / (w - 2) ** 3, w, 2) - a.Rational(2, 441))
ck(a.limit(C / (S**2 * (w * w - 4) ** 3), w, 2) - a.Rational(1, 73728))
assert H((P + N).diff(d).subs(d, D)).subs(w, 2) > 0
ck(a.limit(bet * b0 * w**3, w, a.oo) - 4)
# W_z(y), d stationary and the large-w extremum
t = 4 * s * s * z
m0 = 1 - a.sqrt(2 * t / (2 + y + t))
NW = (N + d * y).subs(q, s**2 / (1 + s**2))
ck(NW.diff(d).subs(d, m0))
W = 2 + y + 3 * t - 2 * a.sqrt(2 * t * (2 + y + t))
ck(NW.subs(d, m0) - W)
ck((P.subs(d, D) - D * y).subs(q, s**2 / (1 + s**2)).diff(s).subs(s, 0))
ck(W.diff(s).subs(s, 0).subs(y, 0) + 8 * a.sqrt(z))
ck(W.diff(s, y).subs(s, 0).subs({y: 0, z: 1}) + 2)
vs = Z - s * u
cs = Z - q0 * s * u - 4 * s**4 / i
A = F((P.subs(z, cs) + N.subs(z, vs)).subs(q, q0).subs(w, 1 / s))
ck(a.limit(A.diff(d).subs(d, 1 - s * z), s, 0) - 2 + 8 / z**2)
ck(a.limit(F((S.subs(w, 1 / s) - A.subs(d, 1 - 2 * s)) / s**2), s, 0) - 12 + 4 * u)
print("cubic and inverse-square coefficients OK")
