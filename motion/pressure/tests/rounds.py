"""Check signs, directed bridges and the proposed schedules independently over Q."""

from fractions import Fraction as F
from itertools import product, combinations
import random, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from linear import path, clique, profiles, eliminate, valid, masks


def split(w, sign, delta):
    n = len(sign)
    m = (n + 4) // 4
    assert n == 4 * m - 4
    q = F(1, 1 + w * w)
    B = F(1, w - 1)
    r = F(w - 1, w * w + w - 1)
    S = F(4 * w * w, w * w + 2 * w - 1)
    X = 2 + 4 * q * (S / 2 - 1) / (1 - q) - S * (1 + q) / (2 * (1 - q))
    a = 4 * q / (1 - q)
    b = 4 * B / (1 - r)
    assert all(0 <= d <= S / 2 - 1 for d in delta)
    eq = []

    def attach(i, H, x):
        s = sign[i]
        de = delta[i]
        p = q if (H == (s == 1)) else r
        if H:
            fixed = X - a * de if s == 1 else -X + b * de
            slope = p
        else:
            fixed = X - b * de if s == 1 else -X + a * de
            slope = 1 / p
        eq.append((x, slope, slope * x + (1 - slope) * fixed))

    switch = next((j for j in range(m - 1, n - m) if sign[j] != sign[j + 1]), None)
    if switch is not None:
        sign = [s * sign[switch] for s in sign]
        for i in range(switch - m + 1, switch + 1):
            attach(i, True, -X)
        for i in range(switch + 1, switch + 1 + m):
            attach(i, False, F(0) if i == switch + 1 else X)
    else:
        sign = [s * sign[m - 1] for s in sign]
        j = max(range(m - 1, n - m + 1), key=lambda k: delta[k])
        if j < 2 * m - 2:
            j = n - 1 - j
            sign = sign[::-1]
            delta = delta[::-1]
        assert j - m + 1 >= m - 1
        for i in range(j - m + 1, j + m):
            attach(i, i < j, X - a * delta[j] if i <= j else X)
    for i, (x, p, y) in enumerate(eq[:-1]):
        assert y >= eq[i + 1][0]
        if switch is None or i != m - 1:
            assert eq[i + 1][-1] >= x
    for j, block in enumerate([eq[:m], eq[-m:]]):
        # Products of the adjacent multipliers factor the round trip.
        for i in range(m - 1):
            pp = block[i][1] * block[i + 1][1]
            assert pp >= 1 if j else pp <= 1
    return switch is not None


def schedules(labels, path0, w):
    n = len(labels)
    H = [i for i, c in enumerate(labels) if c == "H"]
    L = [i for i, c in enumerate(labels) if c == "L"]
    if path0:
        if w == 2:
            groups = [[i] for i in range(n)]
        else:
            pos = [labels[i : i + 2] != "LL" for i in range(n - 1)]
            merge = sum(pos) * 2 >= n - 1
            groups = [[0]]
            for i, b in enumerate(pos):
                if b == merge:
                    groups[-1].append(i + 1)
                else:
                    groups.append([i + 1])
        result = [None] * n

        def assign(g, l):
            if g:
                k = len(g) // 2
                for i in g[k]:
                    result[i] = l
                assign(g[:k], l + 1)
                assign(g[k + 1 :], l + 1)

        assign(groups, 0)
        return result
    if not H or not L:
        return [0] * n
    early = H if len(H) < len(L) - (w != 2) else L[: len(L) - (w != 2)]
    return [early.index(i) if i in early else len(early) for i in range(n)]


def constructive(w, word, edges, stage):
    # All active labels, every possible sequence of response-endpoint bits.
    n = len(word)
    L = 1 + w * w
    v = w * w + w - 1
    directed = tuple(edges) + tuple((j, i) for i, j in edges)
    positive = not any(
        stage[i] == stage[j] and word[i] == word[j] == "L" for i, j in edges
    )
    if not positive:
        assert all(word[i] == word[j] == "L" for i, j in edges if stage[i] == stage[j])
    ancestors = []
    for i in range(n):
        comp = {i}
        for _ in range(n):
            comp.update([a for a, b in directed if b in comp and stage[a] >= stage[i]])
        ancestors.append({a for a, b in directed if b in comp and stage[a] < stage[i]})
    depth = max(stage) + 1
    values = [(8 * L * L) ** (r + 2) for r in range(2**depth - 1)]
    indices = sorted(range(n), key=lambda i: stage[i])
    fac = 2 * L * v
    # lambda is an integer multiple of fac. The two coefficients are 1 and (q+r)/2.
    for realized in product((False, True), repeat=n):
        rank = [0] * n
        dec = [0] * n
        for i in indices:
            lo = 0
            hi = len(values) - 1
            for j in ancestors[i]:
                if realized[j] == positive:
                    lo = max(lo, rank[j] + 1)
                else:
                    hi = min(hi, rank[j] - 1)
            assert lo <= hi
            rank[i] = (lo + hi) // 2
            coeff = (fac if word[i] == "H" else v + L * (w - 1)) if positive else -fac
            dec[i] = coeff * values[rank[i]]
        for i, j in directed:
            if realized[i] and not realized[j]:
                if word[i] == "H":
                    assert L * dec[j] > dec[i] - 1
                else:
                    assert (w - 1) ** 2 * dec[j] > v * ((w - 1) * dec[i] + 1), (
                        w,
                        word,
                        stage,
                        realized,
                        dec,
                    )
    return 2**n


def test():
    rng = random.Random(2741)
    count = [0, 0]
    for w in (2, 3, 4, 5, 8, 20):
        Z = F((w - 1) ** 2, w * w + 2 * w - 1)
        for R in range(1, 7):
            m = 2**R
            n = 4 * m - 4
            choices = (
                list(product((1, -1), repeat=n))
                if n <= 12
                else [tuple(rng.choice([1, -1]) for _ in range(n)) for _ in range(15)]
            )
            for sign in choices + [(1,) * n, (-1,) * n] * 5:
                delta = [rng.randrange(501) * Z / 500 for _ in range(n)]
                count[split(w, sign, delta)] += 1
    print("E1 constant-core vs sign-switch", count, flush=True)
    checked = 0
    for w in (2, 3, 5, 8):
        for path0 in (True, False):
            for n in range(2, 8):
                edges = path(n) if path0 else clique(n)
                depths = []
                for word in profiles(n):
                    order = schedules(word, path0, w)
                    depths.append(1 + max(order))
                    checked += constructive(w, word, edges, order)
                goal = (
                    (n.bit_length() if w == 2 else (n + 1).bit_length() - 1)
                    if path0
                    else (n // 2 + 1 if w == 2 else (n + 1) // 2)
                )
                assert max(depths) == goal, (n, path0, w, depths)
    print("E2 constructive histories", checked)
    # E3 heterogeneous witness, arbitrary label. Center d=1, leaf d=K near L.
    for w in (3, 4, 5, 8, 21):
        n = 8
        K = (w * w + 1) * 10**6 - 1
        delta = [K] * (n - 1) + [10**6]
        for word in profiles(n):
            cuts = eliminate(w, word, tuple((n - 1, i) for i in range(n - 1)), [0] * n)
            assert valid(cuts, delta), (w, word)
        assert not valid(eliminate(w, "HLL", path(3), [0] * 3), [1] * 3)
    print("E3 exact tangent star checks", 5 * 2**8)


if __name__ == "__main__":
    test()
