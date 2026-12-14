"""Tree policies. Fractions in tests, reals in the two-joint experiments."""

from bounds import base, tree_loss, width, tree_ratio, ratio
import networkx as nx


def setup(q, k, n, static=False):
    D = base(q)
    A = D if static else (D * D / (q + D) if n == 3 else width(q, k))
    # use exactly rational arithmetic when q is rational
    z = max(0 * q, (2 * A - 1) / (2 * A + 1))
    return (1 + 0 * q) / (2 * (1 + z)), 2 * z / (1 - q), z


def h(b, p, t):
    return b + max(p * (t - b), (t - b) / p)


def delta(b, p, t):
    return min(0, t - b) + max(0, t - b) / p


def balance(b, p, m):
    return 2 * (m - b) / (1 + p)


def box(q, u, z, alpha, short=False):
    P = u * (1 + q) / 2
    r = min(1 + 0 * q, (alpha + 1) / u) if u else 1 + 0 * q
    l = max(q, (alpha - 1) / u) if u else q
    unit = 4 * (1 - z) * (1 if short else base(q))
    b = (2 * alpha - 2 * P) / unit + (1 + 0 * q) / 2
    return b, l / r, r, unit


def pack(tree):
    assert nx.is_tree(tree) and set(tree) == set(range(len(tree)))
    centers = sorted(nx.center(tree))
    k = nx.diameter(tree)
    parent = {v: None for v in centers}
    layers = [centers[:1]]
    if len(centers) == 2:
        layers.append(centers[1:])
    new = centers
    while new:
        old = new
        new = []
        for x in old:
            for j in sorted(tree[x]):
                if j not in parent:
                    parent[j] = x
                    new.append(j)
        if new:
            layers.append(new)
    return k, centers, parent, layers


def start(b, p, e, upper):
    if upper:
        return -delta(1 - b, p, -e)
    return delta(b, p, -e)


def pair(q, s, stage, b, p, first_high, second_high, y):
    e = s / (2 * q)
    if first_high == second_high:
        return start(b, p, e, first_high)
    if not first_high:
        return -pair(q, s, stage, 1 - b, p, True, False, 1 - y)
    return delta(b, p, -e if stage == 0 else max(-e, y - 1 + s))


def launch(plan, stage, i, q, boxes, seen, policy="tree"):
    k, C, par, layers = plan
    b, p = boxes[i][:2]
    if policy == "silent":
        return balance(b, p, (1 + 0 * q) / 2)
    s = tree_loss(q, k)
    if policy == "greedy":
        j = par[i] if par[i] != None else C[0]
        return balance(b, p, seen[j] if stage else (1 + 0 * q) / 2)
    twin = len(C) == 2 and policy != "one_root"
    if twin and stage <= 1:
        return pair(
            q,
            s,
            stage,
            b,
            p,
            2 * boxes[C[0]][0] > 1,
            2 * boxes[C[1]][0] > 1,
            seen.get(C[0], 0),
        )
    if stage == 0:
        return delta(b, p, 0)
    j = par[i]
    if j is None:
        j = C[0]
    e = s / (2 * q) if twin else 0
    length = stage - int(twin)
    if not twin and len(C) == 2 and stage >= 2:
        node = i
        while par[node] is not None:
            node = par[node]
        if node == C[0]:
            length -= 1
    for _ in range(length):
        e = (e + s) / q
    return delta(b, p, max(-e, seen[j] - 1 + s))


def short_actions(q, boxes):
    """Three-vertex path 0,1,2. Yield a layer, receive a dict of observations."""
    D = base(q)
    R = D / (q + D)
    A = D * R
    b = [min(1, max(0, v[0])) for v in boxes]

    def act(i, x):
        return balance(*boxes[i][:2], x)

    i, j = sorted([0, 2], key=lambda k: b[k])
    if q * q + 4 * q >= 1:
        # C7 with pilot zero
        y = yield {1: act(1, (1 + 0 * q) / 2)}
        yield {v: act(v, y[1]) for v in [0, 2]}
    elif 2 * (b[j] - b[i]) <= 1:
        y = yield {1: act(1, (b[i] + b[j]) * (1 + 0 * q) / 2)}
        yield {v: act(v, y[1]) for v in [0, 2]}
    else:
        if 2 * b[1] < b[i] + b[j]:
            i, j = j, i
        x = yield {i: act(i, (1 - q) * b[1] + q * b[j])}
        lower = max(x[i] - A, b[j] - R)
        upper = min(x[i] + A, b[j] + R)
        y = yield {1: act(1, (lower + upper) / 2)}
        yield {j: act(j, y[1])}


def depth_policy(q, depth, history, b, p):
    """D1 for any ancestor list. Restrict to small d for exact Fractions."""
    if not history:
        return delta(b, p, 0)
    N = 2 ** (depth - 1)
    s = (1 + q * 0) / sum(q ** (-j) for j in range(N))
    t = max(history) - 1 + s
    for i in range(2 ** (depth - len(history) - 1) - 1):
        t = s + max(q * t, t / q)
    return delta(b, p, t)
