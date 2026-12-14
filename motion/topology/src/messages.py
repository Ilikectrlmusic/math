"""One closed interval per subtree. Nominal fixed-order optimum, D5."""

from math import inf


def hi(b, p, x):
    return b + max(p * (x - b), (x - b) / p)


def inv(b, p, x):
    return b + min((x - b) / p, p * (x - b))


def orient(plan):
    k, C, parent, layers = plan
    par = parent.copy()
    if len(C) > 1:
        par[C[1]] = C[0]
    return par, [i for layer in layers for i in layer]


def solve(par, order, boxes, G, cap=None):
    lower, upper = (-inf, inf) if cap is None else cap
    a = [lower] * len(order)
    u = [upper] * len(order)
    for i in reversed(order):
        b, p = boxes[i][:2]
        l = hi(b, p, a[i])
        r = inv(b, p, u[i])
        if l > u[i]:
            return
        j = par[i]
        if j is None:
            continue
        radius = G * (1 + p) / (1 - p) if p < 1 else inf
        a[j] = max(a[j], l - G, b - radius)
        u[j] = min(u[j], r + G, b + radius)
        if a[j] > u[j]:
            return
    return list(zip(a, u))


def minimize(plan, boxes, limit, steps=18):
    par, order = orient(plan)
    low = 0.0
    upper = limit + 1e-11
    best = solve(par, order, boxes, upper, (-2.0, 3.0))
    assert best is not None
    for _ in range(steps):
        mid = (upper + low) / 2
        table = solve(par, order, boxes, mid, (-2.0, 3.0))
        if table is None:
            low = mid
        else:
            best = table
            upper = mid
    return par, best, upper


def action(data, i, box, seen):
    par, table, G = data
    b, p = box[:2]
    l, u = table[i]
    if par[i] is not None:
        y = seen[par[i]]
        l = max(l, y - G)
        u = min(u, y + G)
        goal = y
    else:
        goal = (l + u) / 2
    # Saturate the balanced target. In finite precision the interval can be
    # crossed by packet roundoff. Take its midpoint in that case.
    a = l - b
    vmin = max(a, a / p)
    a = u - b
    vmax = min(a, a / p)
    if vmin > vmax:
        return (vmin + vmax) / 2
    return min(vmax, max(vmin, 2 * (goal - b) / (1 + p)))
