"""Necessary conditions across one intermediate edge of unrestricted capacity.

The earlier prefix ends at layer i. The next bounded alphabet has size n
at layer i+2. The last alphabet has size seven at layer 5. All signs are
independent, and no symmetry between opposite observations is imposed.
"""
from itertools import combinations, permutations, product
from boxes import domains
from logic import AXES, CUTS, END, GAINS, SIGNS, generate


def gains(b):
    return ((0, 0), (1, 1), (1-b, b))


def maximal(boxes):
    """Keep an inclusion-maximal superset of each box, for one-sided bounds only."""
    result = []
    for lo, hi in sorted(boxes, key=lambda z: sum(z[0])-sum(z[1])):
        if not any(all(l[a] <= lo[a] and hi[a] <= h[a] for a in AXES) for l, h in result):
            result.append((lo, hi))
    return result


def ranges(rank, layer):
    if layer == 3:
        return [maximal(domains(rank, 2)[min(t, 7-t)]) for t in SIGNS]
    if layer != 4:
        raise ValueError('last bounded intermediate layer must be 3 or 4')
    rows = [[] for _ in SIGNS]
    for x, y in permutations(range(7), 2):
        t = sum((rank[a][x] > rank[a][y]) << a for a in AXES)
        lo, hi = zip(*[(min(v[x], v[y])+1, max(v[x], v[y])) for v in rank])
        rows[t].append((lo, hi))
    return [maximal(row) for row in rows]


def add_suffix(f, rank, i, count, n):
    add, var = f.add, f.var
    last = i+2
    letters = range(n)

    def lt(a, x, y, low):
        if x == y:
            return -1
        if x > y:
            return -lt(a, y, x, low)
        # There is no first-use convention across the skipped edge.
        # Relabel the last intermediate states by l on the first axis.
        if a == 0 and low:
            return 1
        return var('order', last, a, x, y, low)

    def rel(a, x, y, b):
        if x == y:
            return -1
        return var('R', last, a, x, y, b)

    def bound(a, x, b, u, k):
        if k <= 1:
            return 1
        if k >= 7:
            return -1
        return var('bound', last, x, a, b, u, k)

    # The same two orders, Ferrers closures, and three projection inequalities
    # used at ordinary non-root layers in logic.py.
    for a in AXES:
        for u in GAINS:
            for x, y, z in combinations(letters, 3):
                cycle = (lt(a, x, y, u), lt(a, y, z, u), lt(a, z, x, u))
                add(*cycle)
                add(*(-c for c in cycle))
            for x, b, k in product(letters, GAINS, CUTS):
                add(-bound(a, x, b, u, k), bound(a, x, b, u, k-1))
        for x, y in permutations(letters, 2):
            for b in GAINS:
                r = rel(a, x, y, b)
                add(-r, lt(a, y, x, 1))
                add(-r, lt(a, y, x, 0))
                for w in letters:
                    if w not in (x, y):
                        add(-r, -lt(a, x, w, 1), rel(a, w, y, b))
                        add(-r, -lt(a, w, y, 0), rel(a, x, w, b))
                for g, h in gains(b):
                    for k in CUTS:
                        add(-r, -bound(a, y, h, 0, k), bound(a, x, g, 1, k))

    # At a last intermediate state there must be a compatible box for
    # every observation, independently. Supersets give weaker inequalities.
    rows = ranges(rank, last)
    for x, t in product(letters, SIGNS):
        options = []
        for w, (lo, hi) in enumerate(rows[t]):
            z = var('option', last, x, t, w)
            options.append(z)
            for a in AXES:
                b = (t >> a) & 1
                add(-z, -bound(a, x, 1-b, 1, hi[a]+1))
                add(-z, bound(a, x, b, 0, lo[a]))
        add(*options)

    # Ordered pair at a fresh state. An actual pair must agree with each
    # order and force the corresponding comparison at layer i+2.
    candidates = {}
    for w in SIGNS:
        pairs = {}
        for x, y in permutations(letters, 2):
            if (x > y) != (w & 1):
                continue
            r = var('possible', last, w, x, y)
            pairs[x, y] = r
            for a in AXES:
                b = 1-((w >> a) & 1)
                u, v = (x, y) if b == 0 else (y, x)
                add(-r, rel(a, u, v, b))
                add(-r, lt(a, v, u, 1))
                add(-r, lt(a, v, u, 0))
        add(*pairs.values())
        candidates[w] = pairs

    def child(j, t, g, a, h, x):
        # The first outcome is (j,t,g). The next observation uses gain h
        # to repeat the same high/low sign on axis a and sends x.
        return var('child', j, t, g, a, h, x)

    def group(j, a, g, h, u, x):
        # Forget t, retaining its actual high/low sign u at the first step.
        return var('group', j, a, g, h, u, x)

    for j, t in product(range(count), SIGNS):
        for g in GAINS:
            for w in SIGNS:
                choices = []
                for (x, y), possible in candidates[w].items():
                    z = var('use', i, j, t, g, w, x, y)
                    add(-z, possible)
                    choices.append(z)
                    for a in AXES:
                        u = ((t >> a) & 1) ^ g
                        h = u ^ ((w >> a) & 1)
                        add(-z, child(j, t, g, a, h, (x, y)[h]))
                add(*choices)
            for a, h, x in product(AXES, GAINS, letters):
                u = ((t >> a) & 1) ^ g
                c = child(j, t, g, a, h, x)
                for k in CUTS:
                    v = bound(a, x, 1-h, u, k)
                    # Alternation recovers the same parent endpoint.
                    # Repetition compares against the opposite endpoint.
                    l = var('cut', i, j, t, a, u if h != g else 1-u, k)
                    if u:
                        add(-c, -l, v)
                    else:
                        add(-c, l, -v)
                add(-c, group(j, a, g, h, u, x))
        # Propagate the comparison born at this very position.
        for a in AXES:
            b = 1-((t >> a) & 1)
            for g, h in gains(b):
                for x, y in product(letters, repeat=2):
                    add(-child(j, t, b, a, g, x), -child(j, t, 1-b, a, h, y),
                        rel(a, x, y, b ^ g ^ h))

    # Comparisons already present at layer i travel twice.
    for j, w in permutations(range(count), 2):
        for a, b in product(AXES, GAINS):
            r = var('R', i, a, j, w, b)
            for g, h in gains(b):
                typ = b ^ g ^ h
                for u, v in gains(typ):
                    for x, y in product(letters, repeat=2):
                        add(-r, -group(j, a, g, u, 1, x), -group(w, a, h, v, 0, y),
                            rel(a, x, y, typ ^ u ^ v))


def skip(rank, sizes, n, fixed_masks=()):
    i = len(sizes)-1
    if i not in (1, 2):
        raise ValueError('missing bounded position layer')
    f = generate(rank, sizes, levels=range(i+1), fixed_masks=fixed_masks)
    add_suffix(f, rank, i, sizes[i], n)
    return f
