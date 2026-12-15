"""Eliminate actions in reverse order for a prescribed batched protocol. Exact integers."""

from math import gcd
from itertools import product
from functools import lru_cache


def path(n):
    return tuple((i, i + 1) for i in range(n - 1))


def clique(n):
    return tuple((i, j) for i in range(n) for j in range(i + 1, n))


def canon(r):
    d = gcd(*r)
    return tuple(x // d for x in r) if d > 1 else tuple(r)


def masks(n):
    for i in range(1, 2**n):
        yield tuple(1 - ((i >> k) & 1) for k in range(n))


def profiles(n):
    for s in product("HL", repeat=n):
        yield "".join(s)


def raw(w, labels, edges):
    # Rows mean a.delta + b.x > 0.  L=1+w^2, w>=2 integer.
    n = len(labels)
    L = 1 + w * w
    for i, j in edges:
        for a, b in [(i, j), (j, i)]:
            row = [0] * (2 * n)
            if labels[a] == "H":
                row[n + b] = L
                row[n + a] = -1
                row[a] = 1
            else:
                row[n + b] = (w - 1) ** 2
                row[n + a] = -(w * w + w - 1) * (w - 1)
                row[a] = -(w * w + w - 1)
            yield tuple(row)


def eliminate(w, labels, edges, stages, history=None):
    return project(set(raw(w, labels, edges)), len(labels), stages, history)


def project(rows, n, stages, history=None):
    offset = len(next(iter(rows))) - n
    for level in sorted(set(stages), reverse=True):
        for idx, stage in enumerate(stages):
            if stage != level:
                continue
            k = offset + idx
            if history is not None:
                history.append((idx, rows))
            pos = [r for r in rows if r[k] > 0]
            neg = [r for r in rows if r[k] < 0]
            rows = {r for r in rows if not r[k]}
            for l in pos:
                for h in neg:
                    # An earlier arm cannot simultaneously realize both endpoints.
                    if any(
                        a * b < 0 and stages[j] < stage
                        for j, (a, b) in enumerate(zip(l[offset:], h[offset:]))
                    ):
                        continue
                    v = tuple(l[k] * b - h[k] * a for a, b in zip(l, h))
                    if not any(v[offset:]):
                        if max(v) <= 0:
                            return None
                        if min(v) >= 0:
                            continue
                    rows.add(canon(v))
    return sorted({r[:offset] for r in rows})


def valid(cuts, delta):
    return cuts is not None and all(
        sum(a * b for a, b in zip(c, delta)) > 0 for c in cuts
    )


def trim(cuts, L):
    # Simplify over delta_i > q delta_(i+1) in both directions, path only.
    from fractions import Fraction as Q

    if cuts is None:
        return None
    out = set()
    for row in cuts:

        def inf(sign):
            v = sign * row[-1]
            for x in reversed(row[:-1]):
                v = sign * x + (v * L if v < 0 else Q(v, L))
            return v

        if inf(-1) >= 0:
            return None
        if inf(1) < 0:
            out.add(row)
    return frozenset(out)


def families(w, word):
    n = len(word)
    e = path(n)
    out = []
    for order in masks(n):
        rows = trim(eliminate(w, word, e, order), 1 + w * w)
        if rows is None or any(a <= rows for a, b in out):
            continue
        if not rows:
            return [(rows, order)]
        out = [(a, b) for a, b in out if not rows < a] + [(rows, order)]
    return out


if __name__ == "__main__":
    import sys

    for n in range(6, 10):
        w = 3
        for word in (
            "H" * (n // 2) + "L" * (n - n // 2),
            "L" * (n // 2) + "H" * (n - n // 2),
        ):
            fs = families(w, word)
            print(
                word,
                len(fs),
                sum(len(r) for r, order in fs),
                min([len(r) for r, _ in fs], default=None),
            )
            print(*[(order, sorted(r)[:3]) for r, order in fs[:3]])
