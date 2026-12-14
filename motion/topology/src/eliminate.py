"""Backward elimination for any fixed order. All inequalities have the form
y_j >= a*y_i+b, with a>0. Numbers may be Fraction or float.
"""

from itertools import product


def add(function, a, b):
    if a not in function or function[a] < b:
        function[a] = b


def simplify(lines):
    # Keep only lines on the upper envelope.
    hull = []
    for a, b in sorted(lines.items()):
        while len(hull) > 0:
            A, B, start = hull[-1]
            z = (B - b) / (a - A)
            if start is None or z > start:
                break
            hull.pop()
        hull.append((a, b, z if hull else None))
    return {a: b for a, b, _ in hull}


def feasible(edges, boxes, order, G, one, policy=False, stats=None):
    n = len(boxes)
    assert sorted(order) == list(range(n))
    zero = one - one
    arcs = {i: {} for i in range(n)}
    for i, j in edges:
        arcs[i][j] = {one: -G}
        arcs[j][i] = {one: -G}
    # Bounds are generated during elimination. For unattached components,
    # leave a missing bound free. Both orientations of each arc are present.
    low = [None] * n
    high = [None] * n
    table = []
    for v in reversed(order):
        b, p = boxes[v]
        A = arcs.pop(v)
        B = {i: arcs[i].pop(v) for i in A}
        row = (v, low[v], high[v], A, B)
        if policy:
            table.append(row)
        if stats is not None:
            stats.append((len(A), sum(map(len, A.values()))))
        # Compose all ordered pairs, including i=j. The latter give unary bounds.
        for m in set((p, one / p)):
            c = (one - m) * b
            if low[v] is not None and high[v] is not None and m * low[v] + c > high[v]:
                return None if policy else False
            for i, lin in B.items():
                for a, d in lin.items():
                    s, t = m * a, m * d + c
                    if high[v] is not None:
                        w = (high[v] - t) / s
                        if high[i] is None or w < high[i]:
                            high[i] = w
                    for j, lout in A.items():
                        for e, f in lout.items():
                            u, w = e * s, e * t + f
                            if i != j:
                                add(arcs[i].setdefault(j, {}), u, w)
                            elif u == one:
                                if w > zero:
                                    return None if policy else False
                            elif u < one:
                                y = w / (one - u)
                                if low[i] is None or y > low[i]:
                                    low[i] = y
                            else:
                                y = w / (one - u)
                                if high[i] is None or y < high[i]:
                                    high[i] = y
            if low[v] is not None:
                for j, lout in A.items():
                    for e, f in lout.items():
                        w = e * (m * low[v] + c) + f
                        if low[j] is None or w > low[j]:
                            low[j] = w
        for i in A:
            if low[i] is not None and high[i] is not None and low[i] > high[i]:
                return None if policy else False
            for j in A:
                if i != j:
                    arcs[i][j] = simplify(arcs[i][j])
    return table[::-1] if policy else True


def play(table, boxes, gains):
    history = {}
    for v, l, h, A, B in table:
        b, p = boxes[v]
        for i, maps in B.items():
            for a, d in maps.items():
                y = a * history[i] + d
                if l is None or y > l:
                    l = y
        for j, maps in A.items():
            for a, d in maps.items():
                y = (history[j] - d) / a
                if h is None or y < h:
                    h = y
        upper = None if h is None else b + min(p * (h - b), (h - b) / p)
        if l is not None and upper is not None:
            assert l <= upper
        t = b
        if l is not None:
            t = max(t, l)
        if upper is not None:
            t = min(t, upper)
        u = (t - b) if t <= b else (t - b) / p
        history[v] = b + gains[v] * u
    return [history[k] for k in range(len(boxes))]
