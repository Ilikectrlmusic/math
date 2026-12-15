"""Skip entire subwords of the sufficient fixed-order policy (C4).
Use Fraction or another exact ordered field for verification. Operation counts
are in a unit-cost arithmetic model. No claim of stability in binary64.
"""

from bisect import bisect_right
from causal import gate, impulse


class Skip:
    def __init__(self, order, G):
        self.order = order
        self.G = G
        self.n = len(order)
        self.edges = sorted(
            {
                v
                for b, q in order
                if q < 1
                for v in (b - G / (1 - q), b + q * G / (1 - q))
            }
        )
        self.rows = []
        for i in range(len(self.edges) + 1):
            # Same affine extensions for an entire cell, composed in reverse order.
            row = [(1, 0)]
            for b, q in reversed(order):
                if q == 1:
                    c, d = 1, 0
                elif i < len(self.edges) and self.edges[i] <= b - G / (1 - q):
                    c, d = q, b * (1 - q) - G
                elif i and self.edges[i - 1] >= b + q * G / (1 - q):
                    c, d = 1 / q, b * (1 - 1 / q) - G
                else:
                    c, d = 1, 0
                a, h = row[-1]
                row.append((a * c * a, a * (c * h + d) + h))
            self.rows.append(row[::-1])
        self.calls = self.expanded = self.leaves = 0

    def apply(self, x, first=0):
        """Evaluate the sufficient function for order[first:] at x."""
        j = bisect_right(self.edges, x)

        def visit(i, v):
            nonlocal j
            self.calls += 1
            if i == self.n:
                return v
            a, h = self.rows[j][i]
            candidate = a * v + h
            if j == len(self.edges) or candidate < self.edges[j]:
                return candidate
            self.expanded += 1
            v = visit(i + 1, v)
            v = gate(*self.order[i], self.G, v)
            self.leaves += 1
            while j < len(self.edges) and self.edges[j] <= v:
                j += 1
            return visit(i + 1, v)

        return visit(first, x)

    def action(self, first, left):
        t = self.apply(left, first + 1)
        return impulse(*self.order[first], t)
