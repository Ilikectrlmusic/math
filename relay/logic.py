"""Generate the necessary integer constraints for a five-edge path ending in seven letters.

All indices are zero based. A sign mask has bit a equal to 1 if the q
branch is high on axis a. Gains q,1 are encoded by 0,1. A literal with
absolute value one is a constant. No SAT library is used to make CNFs.
"""
from itertools import combinations, permutations, product
from pathlib import Path

HERE = Path(__file__).resolve().parent
AXES = range(3)
SIGNS = range(8)
GAINS = range(2)
CUTS = range(2, 7)  # nontrivial thresholds on a cut in 1..6
END = 5


def orders():
    with (HERE / 'results' / 'five.txt').open(encoding='ascii') as stream:
        rows = [tuple(tuple(map(int, w)) for w in line.split()[:3]) for line in stream]
    if len(rows) != 47 or len(set(rows)) != 47 or any(
            sorted(r) != list(range(7)) for triple in rows for r in triple):
        raise ValueError('bad list of terminal orders')
    return rows


class Formula:
    def __init__(self):
        self.ids = {('true',): 1}
        self.clauses = [(1,)]

    def var(self, *key):
        return self.ids.setdefault(key, len(self.ids) + 1)

    def add(self, *lits):
        if 1 not in lits:
            self.clauses.append(tuple(lit for lit in lits if lit != -1))

    def write(self, stream):
        stream.write(f'p cnf {len(self.ids)} {len(self.clauses)}\n')
        for clause in self.clauses:
            stream.write(' '.join(map(str, clause)) + ' 0\n')


def generate(rank, sizes, *, levels=(), fixed_masks=()):
    """Use the indicated prefix capacities, including the implicit root size 1.

    The suffix through depth 5 is summarized by bounds on alternating
    high and low continuations. A shorter prefix relaxes the other capacities.
    """
    # With an unrestricted first edge, retain just the specified root masks.
    # Each root outcome has its own independent successor, even if the
    # physical strategy actually used the same message.
    if fixed_masks and (sizes[1] != 2 * len(set(fixed_masks)) or
                        any(t not in SIGNS for t in fixed_masks)):
        raise ValueError('bad choice of root experiments')
    f = Formula()
    add, var = f.add, f.var
    depth = len(sizes) - 1
    if not (1 <= depth <= END and sizes[0] == 1 and (depth < END or sizes[-1] == 7)):
        raise ValueError('bad prefix sizes')

    def order(i, a, x, y, low):
        # Is x below y in the order by l (low=1) or h (low=0)?
        if x == y:
            return -1
        if x > y:
            return -order(i, a, y, x, low)
        return var('order', i, a, x, y, low)

    def relation(i, a, x, y, b):
        # At the terminal only the consequence r(x)>r(y) is retained.
        if x == y:
            return -1
        if i == END:
            return 1 if rank[a][x] > rank[a][y] else -1
        return var('R', i, a, x, y, b)

    def bound(i, x, a, b, high, k):
        # U^b(x) >= k for high=1, V^b(x) >= k for high=0.
        if i == END:
            return 1 if rank[a][x] + (1 - high) >= k else -1
        if k <= 1:
            return 1
        if k >= 7:
            return -1
        return var('bound', i, x, a, b, high, k)

    def cut(i, j, t, a, high, k):
        if k <= 1:
            return 1
        if k >= 7:
            return -1
        return var('cut', i, j, t, a, high, k)

    def send(i, j, t, b, x):
        return var('send', i, j, t, b, x)

    def branch(i, a, j, b, high, x):
        # Some sign at j uses gain b with the indicated sign and sends x.
        return var('branch', i, a, j, b, high, x)

    for i, count in enumerate(sizes):
        signs = fixed_masks if i == 0 and fixed_masks else SIGNS
        if i and i < END:
            for a in AXES:
                for u in GAINS:
                    for x, y, w in combinations(range(count), 3):
                        cycle = (order(i, a, x, y, u), order(i, a, y, w, u),
                                 order(i, a, w, x, u))
                        add(*cycle)
                        add(*(-z for z in cycle))
                    for x, b in product(range(count), GAINS):
                        for k in CUTS:
                            add(-bound(i, x, a, b, u, k), bound(i, x, a, b, u, k-1))
                for x, y in permutations(range(count), 2):
                    for b in GAINS:
                        r = relation(i, a, x, y, b)
                        add(-r, order(i, a, y, x, 1))
                        add(-r, order(i, a, y, x, 0))
                        for w in range(count):
                            if w != x and w != y:
                                add(-r, -order(i, a, x, w, 1), relation(i, a, w, y, b))
                                add(-r, -order(i, a, w, y, 0), relation(i, a, x, w, b))
                        for g, h in ((0, 0), (1, 1), (1-b, b)):
                            for k in CUTS:
                                add(-r, -bound(i, y, a, h, 0, k), bound(i, x, a, g, 1, k))
        # Local constraints on the opposite corners of a position.
        if i in levels:
            from boxes import domains
            layer = domains(rank, END - i)
            for j, t in product(range(count), signs):
                options = []
                for index, (lo, hi) in enumerate(layer[min(t, 7-t)]):
                    z = var('box', i, j, t, index)
                    options.append(z)
                    for a in AXES:
                        for u, k in enumerate((lo[a], hi[a])):
                            add(-z, cut(i, j, t, a, u, k))
                            add(-z, -cut(i, j, t, a, u, k+1))
                add(*options)
                for a, u, k in product(AXES, GAINS, CUTS):
                    add(-cut(i, j, t, a, u, k), cut(i, j, t, a, u, k-1))
                    b = ((t >> a) & 1) ^ u
                    if i:
                        c = cut(i, j, t, a, u, k)
                        v = bound(i, j, a, b, u, k)
                        if u:
                            add(-v, c)
                        else:
                            add(v, -c)
        if i == depth:
            break
        letters = range(sizes[i+1])
        if i == 0 and fixed_masks:
            for j, t in enumerate(fixed_masks):
                for b in GAINS:
                    add(send(0, 0, t, b, 2*j+b))
        seen = [-1] * len(letters)
        for j, t in product(range(count), signs):
            for b in GAINS:
                add(*(send(i, j, t, b, x) for x in letters))
                for x in letters:
                    z = send(i, j, t, b, x)
                    for y in range(x):
                        add(-z, -send(i, j, t, b, y))
                    if b == 0:
                        add(-z, -send(i, j, t, 1, x))
                    if i + 1 < END:  # number a layer in order of first use
                        if x:
                            add(-z, seen[x-1])
                        new = var('seen', i, j, t, b, x)
                        add(-z, new)
                        add(-seen[x], new)
                        add(-new, z, seen[x])
                        seen[x] = new
                    for a in AXES:
                        u = ((t >> a) & 1) ^ b
                        if i:
                            add(-z, branch(i, a, j, b, u, x))
                        for k in range(1, 8):
                            target = bound(i+1, x, a, 1-b, u, k)
                            if i in levels:
                                c = cut(i, j, t, a, u, k)
                                add(-z, -target, c)
                                add(-z, target, -c)
                            elif i:
                                v = bound(i, j, a, b, u, k)
                                if u:
                                    add(-z, -v, target)
                                else:
                                    add(-z, v, -target)
            choices = []
            for x, y in permutations(letters, 2):
                p = var('pair', i, t, x, y)
                z = var('choice', i, j, t, x, y)
                choices.append(z)
                first, second = send(i, j, t, 0, x), send(i, j, t, 1, y)
                add(-first, -second, z)
                add(-z, first)
                add(-z, second)
                add(-z, p)
            add(*choices)
        for t in signs:
            add(*(var('pair', i, t, x, y) for x, y in permutations(letters, 2)))
            for x, y in permutations(letters, 2):
                p = var('pair', i, t, x, y)
                add(-p, *(var('choice', i, j, t, x, y) for j in range(count)))
                for a in AXES:
                    b = 1 - ((t >> a) & 1)
                    hi, lo = (x, y) if b == 0 else (y, x)
                    add(-p, relation(i+1, a, hi, lo, b))
                    if i+1 < END:
                        add(-p, order(i+1, a, lo, hi, 1))
                        for g, h in ((0, 0), (1, 1), (1-b, b)):
                            for k in CUTS:
                                add(-p, -bound(i+1, lo, a, h, 0, k), bound(i+1, hi, a, g, 1, k))
        # Propagation through two different observations. Use only implications.
        for x, y in permutations(range(count), 2):
            for a, b in product(AXES, GAINS):
                r = relation(i, a, x, y, b)
                for g, h in ((0, 0), (1, 1), (1-b, b)):
                    for w, z in product(letters, repeat=2):
                        add(-r, -branch(i, a, x, g, 1, w), -branch(i, a, y, h, 0, z),
                            relation(i+1, a, w, z, b ^ g ^ h))
    return f
