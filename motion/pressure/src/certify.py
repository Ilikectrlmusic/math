"""Standalone exact checker. Only Python standard library. No numerical optimizer."""

from fractions import Fraction as Q
from pathlib import Path
from decimal import Decimal, localcontext
import json, csv


def decode(row):
    m = 10 ** row["scale"]
    return {name: Q(k, m) for name, k in row.items() if name not in ("regime", "scale")}


def exact(w, candidate):
    w = Q(w)
    assert w > 2
    L = 1 + w * w
    q = 1 / L
    D = (1 - q) / (1 + q)
    S = 4 * w * w / (w * w + 2 * w - 1)
    data = decode(candidate)
    c, v, y, m = (data[k] for k in ["c", "v", "yplus", "yminus"])
    assert 0 < v < c < S / 2 - 1 and 0 <= m <= y <= 2
    J = 2 / (1 - q)

    def pos(x):
        return 4 * x * (1 - x) / ((1 - q) * (1 + x))

    def neg(x):
        return -4 * q * x * (1 + x) / ((1 - q) * (1 - x))

    def upper(tag, z, target, high):
        # A tangent is an upper bound for a concave intercept in d.
        x = data[tag + ("p" if high else "n")]
        assert 0 <= x <= D
        if high:
            at = (2 - target) * x + z * pos(x)
            slope = 2 - target + 4 * z / (1 - q) * (2 / (1 + x) ** 2 - 1)
        else:
            at = (2 + target) * x + z * neg(x)
            slope = 2 + target - 4 * q * z / (1 - q) * (2 / (1 - x) ** 2 - 1)
        return at + max(-x * slope, (D - x) * slope)

    Rp = max(upper("hv", v, y, True), upper("hv", v, y, False))
    Rm = max(upper("lv", v, m, True), upper("lv", v, m, False))
    cp = upper("hc", c, y, True)
    cm = upper("lc", c, m, False)
    # Binary decision threshold: the two available segments cover [m,y].
    hi = max(2 + J * (c - q * v), Rp + cp, Rm + cm, (Rp + Rm + D * (y - m)) / 2)
    lo_cut = y - (hi - Rp) / D
    hi_cut = m + (hi - Rm) / D
    assert lo_cut <= hi_cut
    threshold = (max(lo_cut, m) + min(hi_cut, y)) / 2
    assert m <= threshold <= y
    assert Rp + max(cp, D * (y - threshold)) <= hi
    assert Rm + max(cm, D * (threshold - m)) <= hi
    padding = min(Rp, Rm, hi - Rp, hi - Rm)
    # Affine lower cuts for all pairs of proposed pilots, in the order
    # constant term, coefficient at central bias, coefficient at leaf bias.
    a, b, d = (data[k] for k in ("a", "b", "d"))
    assert 0 <= a <= b <= D and 0 <= d <= D
    f = (a + b) / (D + b)
    cuts = [
        (2, J, -J * q),
        (4 * d, pos(d), neg(d)),
        (2 * (a + f * D + (1 - f) * b), neg(a), f * pos(D) + (1 - f) * neg(b)),
    ]
    u, z = data["muI"], data["muA"]
    assert 0 <= u and 0 <= z and u + z <= 1
    wt = (u, z, 1 - u - z)
    b0, b1, b2 = [sum(x * y for x, y in zip(col, wt)) for col in zip(*cuts)]
    # Minimize the weighted necessary plane on the enclosing unit square.
    lo = b0 + min(0, b1) + min(0, b2)
    assert 2 < lo <= hi < S, (w, float(hi - lo), float(S - hi))
    assert hi - lo < Q(1, 10**48), (w, float(hi - lo))
    Hgain = 1 / hi - 1 / S
    return dict(
        padding=padding,
        L=L,
        q=q,
        w=w,
        D=D,
        S=S,
        c=c,
        v=v,
        yp=y,
        ym=m,
        threshold=threshold,
        G_lower=lo,
        G_upper=hi,
        G_width=hi - lo,
        Hgain_lower=Hgain,
        Hgain_upper=1 / lo - 1 / S,
        relative=S / hi - 1,
        cubic=Hgain / (L - 5) ** 3,
        square=Hgain * L**2,
    )


def save():
    table = json.loads(Path("results/candidates.json").read_text())
    rows = []

    def dd(x):
        with localcontext() as ctx:
            ctx.prec = 23
            return str(Decimal(x.numerator) / x.denominator)

    for k, v in table.items():
        r = exact(k, v)
        row = dict(label=k, regime=v["regime"], **{a: dd(b) for a, b in r.items()})
        rows.append(row)
        print(
            k,
            *(row[a] for a in ("L", "G_width", "Hgain_lower", "relative")),
            flush=True
        )
    with open("results/bounds.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print("passed", len(rows), "max width", max(float(row["G_width"]) for row in rows))


if __name__ == "__main__":
    save()
