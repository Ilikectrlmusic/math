"""Exact, causal controller for a finite path. Standard library only.

For the scientific model in paper/relay.tex. A policy sees its local velocity
at t=1, a single incoming word, and a local secant after its first update.
All example inputs are rational to make the arithmetic exact.
"""
from dataclasses import dataclass
from fractions import Fraction as Q
from graphlib import TopologicalSorter
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
AXES = range(3)
CLASSES = range(4)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read_table(name, extend=0):
    """Return a tuple of layers. A terminal state is represented by an empty row."""
    doc = json.loads((HERE / 'tables' / (name + '.json')).read_text(encoding='ascii'))
    cap, pairs = doc['capacity'], doc['pairs']
    check(name == '_'.join(map(str, cap)), 'filename and alphabet sizes disagree')
    check(len(pairs) == len(cap) > 0 and isinstance(extend, int) and extend >= 0, 'depth')
    previous = 1
    for layer, n in zip(pairs, cap):
        check(len(layer) == previous and type(n) is int and n >= 2, 'state count')
        seen = set()
        for row in layer:
            check(len(row) == 4, 'need four opposite sign classes')
            for x, y in row:
                check(all(type(z) is int and 0 <= z < n for z in (x, y)) and x != y, 'word')
                seen.update((x, y))
        check(len(seen) == n, 'remove unused words')
        previous = n
    for _ in range(extend):
        pairs.append([[[t, 7-t] for t in CLASSES] for _ in range(previous)])
        previous = 8
    pairs.append([[] for _ in range(previous)])
    return tuple(tuple(tuple(map(tuple, row)) for row in layer) for layer in pairs)


def vertices(table):
    for i, layer in enumerate(table):
        for j, row in enumerate(layer):
            for t in (CLASSES if row else (0,)):
                yield (i, j, t)


def arcs(table, axis):
    for i, layer in enumerate(table[:-1]):
        for j, row in enumerate(layer):
            for t, pair in enumerate(row):
                for branch, letter in enumerate(pair):
                    for w in (CLASSES if i+2 < len(table) else (0,)):
                        v, u = (i, j, t), (i+1, letter, w)
                        yield (v, u) if ((t >> axis) & 1) ^ branch else (u, v)


def levels(table, axis):
    pred = {v: [] for v in vertices(table)}
    for x, y in arcs(table, axis):
        pred[y].append(x)
    length = {}
    for v in TopologicalSorter(pred).static_order():
        length[v] = 1 + max((length[u] for u in pred[v]), default=0)
    height = max(length.values())
    return height, {v: z - 1 - height // 2 for v, z in length.items()}


@dataclass(frozen=True)
class Action:
    increment: tuple
    nominal: tuple
    interval: tuple
    mask: int
    pair: tuple
    position: tuple


class Policy:
    def __init__(self, table, mass_ratio):
        self.table = table
        self.depth = len(table) - 1
        L = Q(mass_ratio)
        check(3 < L <= 5, 'requires 3 < L <= 5')
        self.q = q = 1/L
        self.S = 8*(1-q)/(3-q)
        self.heights, level = zip(*(levels(table, a) for a in AXES))
        r = max(self.heights) // 2
        C = [Q(0)]
        for _ in range(r):
            C.append(L * (1 + C[-1]))
        lam = (1-q)/(1+q)
        omega = (3-q)/(1+q)
        self.gap = min(self.S - 2, self.S/(2*(1+lam+2*omega*C[r])))
        self.G = self.S - self.gap
        self.u = (self.G - 2)/(1-q)
        self.c = (1+q)*self.u
        self.s = (1-q)*(4-self.G)/(1+q)
        self.delta = omega*self.gap
        self.radius = self.delta*C[r]
        self.tau = self.gap/(64*(self.depth+1))

        def value(z):
            return self.delta*C[abs(z)]*(1 if z >= 0 else -1)
        self.F = {v: tuple(value(row[v]) for row in level) for v in vertices(table)}
        self.certify()

    def certify(self):
        """Check all arc margins, including the worst of the two possible scalings."""
        check(2 <= self.G < self.S and 0 <= self.u < 1, 'pilot')
        check(2*self.s-self.G == self.delta > 0, 'margin')
        check(self.s + 2*self.radius <= self.G, 'like signs')
        for v, vec in self.F.items():
            check(max(map(abs, vec)) <= self.radius, f'offset {v}')
        for a in AXES:
            for x, y in arcs(self.table, a):
                lo, hi = self.F[x][a], self.F[y][a]
                check(max(lo, self.q*lo) + self.delta <= min(hi, self.q*hi),
                      f'arc {a} {x} {y}')

    def update(self, i, incoming, alpha):
        """The gain is deliberately unavailable here. alpha is the local velocity at 1."""
        row = self.table[i][incoming]
        a, b = self.q, Q(1)
        if self.u:
            a = max(a, (max(alpha)-1)/self.u)
            b = min(b, (min(alpha)+1)/self.u)
        else:
            check(max(map(abs, alpha)) <= 1, 'measurement outside the pilot range')
        check(a <= b, 'inconsistent observation')
        ratio = a/b
        w = tuple(2*x-self.c for x in alpha)
        mask = sum(int(x >= 0) << j for j, x in enumerate(w))
        t = min(mask, 7-mask) if row else 0
        pos = (i, incoming, t)
        offset = self.F[pos]
        pair = row[t] if row else ()
        if t != mask:
            pair = pair[::-1]
        residual = tuple(x*(1-ratio)/(1+ratio) for x in w)
        check(max(map(abs, residual)) <= self.s, 'conditional envelope')
        D = tuple((-r+f-x)/b for r, f, x in zip(residual, offset, w))
        # Keep the nominal word choice even for an all-zero commanded increment.
        actual = D if any(D) else (self.tau, Q(0), Q(0))
        return Action(actual, D, (a, b), mask, pair, pos)

    def identify(self, alpha, action, secant):
        """Recover the local parameters from two velocity samples separated by tau/2."""
        j = next(j for j in AXES if action.increment[j])
        k = (secant[j]-alpha[j])/action.increment[j]
        load = tuple(k*self.u-x for x in alpha)
        a, b = action.interval
        check(a <= k <= b and max(map(abs, load)) <= 1, 'identified plant')
        word = action.pair[int(2*k > a+b)] if action.pair else None
        return k, load, word

    @staticmethod
    def stop(k, load, velocity):
        """One unit of braking followed by exact gravity/load compensation."""
        return (tuple((x-v)/k for x, v in zip(load, velocity)),
                tuple(x/k for x in load))
