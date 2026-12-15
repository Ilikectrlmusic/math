"""Verify seven-point obstruction from the primitive observations and a true scenario tree.
Pure stdlib. No solver imports; does not use src/linear.py or src/seven.py.
"""

from fractions import Fraction as F
from pathlib import Path
from math import lcm, gcd
import json, gzip, csv
from itertools import product


def reduce_row(row):
    den = lcm(*(v.denominator for v in row))
    row = tuple(int(v * den) for v in row)
    d = gcd(*row) or 1
    return tuple(x // d for x in row)


def primitive(sig, mode):
    rev, flip, choice = mode
    q, r = F(1, 10), F(2, 11)
    S = F(18, 7)
    Z = S / 2 - 1
    X = F(5, 9)
    out = []
    bounds = [(1,) + (0,) * 7]
    I = [tuple(int(i == j) for i in range(8)) for j in range(8)]
    for a in range(7):
        bounds.extend([I[a + 1], tuple(x - y for x, y in zip(I[0], I[a + 1]))])
    for i in range(6):
        for a, b in [(i, i + 1), (i + 1, i)]:
            bounds.append(tuple(10 * x - y for x, y in zip(I[a + 1], I[b + 1])))
            s = sig[a] * (-1 if flip else 1)
            H = a > 3 if rev else a < 3
            # For positive input choose p=q at upper and r at lower; for
            # negative input choose q (or r) at upper and q at lower.
            if H:
                p = r if (s < 0 and choice) else q
                lo, hi = q, q / p
                m = p
            else:
                p = r if s > 0 else q
                lo, hi = q, q / p
                m = 1 / p
            assert q <= lo <= hi <= 1

            def residual(d):
                u = s * 2 * Z * (1 - d) / (1 - q)
                al = min(lo * u, hi * u) + 1 if H else max(lo * u, hi * u) - 1
                assert max(abs(lo * u - al), abs(hi * u - al)) <= 1
                return (S - (1 - m) * (2 * al - X + S / 2)) / (4 * Z)

            c = residual(0)
            row = [c] + 14 * [0]
            row[1 + a] = residual(1) - c
            row[8 + a] = -m
            row[8 + b] = 1
            out.append((a, b, reduce_row(row)))
        if sig[i] != sig[i + 1]:
            v = [-11] + [0] * 7
            v[i + 1] = v[i + 2] = 10
            bounds.append(tuple(v))
    return bounds, out


def fm(rows, idx):
    for j in idx:
        k = 8 + j
        rem = set()
        low = []
        high = []
        for a in rows:
            if a[k] > 0:
                low.append(a)
            elif a[k] < 0:
                high.append(a)
            else:
                rem.add(a)
        for p in low:
            for q in high:
                v = tuple(p[k] * y - q[k] * x for x, y in zip(p, q))
                if not any(v[8:]):
                    if max(v) <= 0:
                        return None
                    if min(v) >= 0:
                        continue
                divisor = gcd(*v)
                rem.add(tuple(x // divisor for x in v))
        rows = rem
    return rows


def expand(raw, mask):
    first = [i for i in range(7) if mask >> i & 1]
    last = [i for i in range(7) if i not in first]
    union = set()
    # First-round vertices without unresolved neighbors can be marginalized.
    boundary = sorted({a for a, b, _ in raw if a in first and b in last})
    for vals in product((0, 1), repeat=len(boundary)):
        high = dict(zip(boundary, vals))
        rows = set()
        for a, b, v in raw:
            if a in first and b in last and not high[a]:
                continue
            if b in first and a in last and high[b]:
                continue
            rows.add(v)
        p = fm(rows, last)
        if p is None:
            return None
        union.update(p)
    p = fm(union, first)
    if p is None:
        return None
    return sorted({row[:8] for row in p})


def mode_bound(sign, record):
    mode = tuple(record["mode"])
    assert len(mode) == 3 and set(mode) <= {0, 1}
    bounds, raw = primitive(sign, mode)
    upper = []
    it = iter(record["dual"])
    for mask in range(1, 128):
        cuts = expand(raw, mask)
        if cuts is None:
            continue
        basis = bounds + cuts
        up = [0] * 8
        for idx, wt in next(it):
            assert (
                type(wt) is int
                and wt > 0
                and type(idx) is int
                and 0 <= idx < len(basis)
            )
            a = basis[idx]
            mag = max(map(abs, a))
            # Round each weighted rational UP. Coordinatewise valid on [1,d] >= 0.
            for j, k in enumerate(a):
                up[j] += (wt * 10**12 * k + mag - 1) // mag
        upper.append(up)
    assert next(it, None) is None
    return [max(z) for z in zip(*upper)], len(upper)


def main():
    proof = json.loads(gzip.decompress(Path("results/seven.json.gz").read_bytes()))
    stats = []
    total = 0
    for t in product((1, -1), repeat=6):
        sig = t[:3] + (1,) + t[3:]
        if sig > sig[::-1]:
            continue
        key = "".join("+" if x == 1 else "-" for x in sig)
        recs = proof.pop(key)
        combined = [0] * 8
        for rec in recs:
            cost, n = mode_bound(sig, rec)
            combined = [a + b for a, b in zip(combined, cost)]
            total += 127
        assert len(combined) == 8
        if min(sig) == 1:
            assert combined[0] <= 0 and max(combined[1:]) < 0, (sig, combined)
        else:
            assert combined[0] + sum(max(0, c) for c in combined[1:]) < 0, (
                sig,
                combined,
            )
        print(key, len(recs), combined, flush=True)
        stats.append((key, len(recs), *combined))
    assert not proof and len(stats) == 36
    with open("results/seven.csv", "w", newline="") as out:
        f = csv.writer(out, lineterminator="\n")
        f.writerow(["signs", "modes", "constant"] + ["d%d" % i for i in range(1, 8)])
        f.writerows(stats)
    print("verified 36 reflections classes, first-action choices checked:", total)


if __name__ == "__main__":
    main()
