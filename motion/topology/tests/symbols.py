"""Exact identities and sufficient rational inequalities. No grid arguments."""

import sympy as sp

q, x, R = sp.symbols("q x R", positive=True)
D = (1 - q) / (1 + q)


def identity(title, expr):
    assert sp.cancel(expr) == 0, title
    print("zero", title)


def positive(title, expr, l, u):
    # Sturm root counts on a closed rational interval
    z = sp.cancel(expr)
    f, g = sp.fraction(z)
    for p in (sp.Poly(f, q), sp.Poly(g, q)):
        assert not p.count_roots(l, u), p
    assert z.subs(q, l) > 0
    print("positive", title, l, u, sp.factor(z))


for L, B, H in [
    (1 / q, 1, (3 - q) / (8 * (1 - q))),
    (1 + x**2, 1 / (x - 1), sp.Rational(1, 2) - (1 - 1 / x) ** 2 / 4),
]:
    r = 1 / (1 + (L - 1) * B)
    S = 1 / H
    identity(
        "D1 silence", 4 * (1 - B * (S / 2 - 1)) - S * (1 / (1 - 1 / L) + r / (1 - r))
    )

even = R / (1 + R)
odd = 2 * R / (1 + q + 2 * R)
identity("D2 even necessary", 1 / ((1 + q) * (1 + R) / (1 - q)) - D * (1 - even))
identity("D2 odd necessary", 1 / (1 + 2 * q * (1 + R / q) / (1 - q)) - D * (1 - odd))
identity(
    "D2 two roots", (1 / q - 1) * q * q / R * odd / (2 * q) + (q / R + 1) * odd - 1
)
identity("D2 one root", (1 / R + 1) * even - 1)
u = sp.Rational(6, 25)
l = sp.Rational(1, 5)
a = D / (q + D)
G = a * D
positive("P3 two nearby leaves", a - D - (1 - D) / 4, l, u)
positive("P3 opposite pair", a - D - q * (1 - D) / 2, l, u)
positive("P3 cross", D * (1 - q) - q, l, u)
positive("P3 cap", a + G - 1 - D / 12, l, u)
positive("P3 ratio", a - sp.Rational(1, 2), l, u)
positive("P3 decreasing", -G.diff(q), l, u)
identity("P3 wing", G.subs(q, l) - sp.Rational(1, 2) - sp.Rational(1, 78))
conn = (1 - q) / (2 * (1 + 2 * q - q * R))
identity(
    "D6 matching recurrence",
    sp.Rational(1, 2) - conn / D - q * conn * (1 - R) / (1 - q),
)
identity(
    "D6 separation",
    conn.subs(R, 0) / (D * (1 - q) / 2) - 1 - 2 * q * q / ((1 + 2 * q) * (1 - q)),
)
