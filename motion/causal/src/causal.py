"""Terminal diameter game. The scalar core accepts Fraction as well as float.
A suffix is a sequence of (baseline, min_gain/max_gain) pairs, in lock order.
"""

from functools import lru_cache
from fractions import Fraction
from scales import value, power, gap


def gate(b, q, G, z):
    """Upper endpoint in cover coordinates, with the no-change alternative."""
    return max(z, b + q * (z - b) - G, b + (z - b) / q - G)


def padded(order, G, z):
    if not order:
        return z
    i = order[0]
    s = padded(order[1:], G, z)
    return padded(order[1:], G, gate(*i, G, s))


def cut(b, q, G, t):
    return b + max(q * (t - b), (t - b) / q) - G


def frontier(order, G, z):
    if not order:
        return z
    t = frontier(order[1:], G, z)
    return frontier(order[1:], G, max(z, cut(*order[0], G, t)))


def adaptive(order, G, z):
    """Exact small-instance recursion, evaluating only the needed abscissae."""
    if not order:
        return z
    best = None
    for i in set(order):
        rem = list(order)
        rem.remove(i)
        y = adaptive(rem, G, z)
        val = adaptive(rem, G, max(z, cut(*i, G, y)))
        if best is None or val < best:
            best = val
    return best


def impulse(b, q, minimum):
    return minimum - b if minimum <= b else (minimum - b) / q


def lock(interval, b, q, tail, G):
    """One lock. No private gain is queried here."""
    left, right = interval
    t = frontier(tail, G, left)
    return impulse(b, q, t)


def update(interval, y, G):
    return max(interval[0], y - G), min(interval[1], y)


def interval_allowed(remaining, G, y):
    return frontier(remaining, G, y - G) <= y


def unit(q):
    return Fraction(1) if isinstance(q, Fraction) else 1.0


def peak(q, N):
    """Full-interval worst endpoint, baselines rescaled to [0,1]."""
    return max(unit(q) / 2, value(q, N // 2, N - N // 2))


def dwell(q, N):
    return (1 + 1 / (2 * peak(q, N))) / 4


def pilot(q, N):
    """Physical initial force under the main theorem."""
    c = peak(q, N)
    z = (2 * c - 1) / (2 * c + 1)
    return 2 * z / (1 - q)


def singleton(q, n):
    return -2 / (1 + q)


def block(q, j, n):
    """First impulse, for j positive ones followed by n zeros."""
    if j == 1:
        return singleton(q, n)
    A = power(q, j - 1)
    G = value(q, j, n)
    return -G / (1 - q) - G * A / (1 - A)


def bridge(q, m):
    """First impulse, for m ones, m zeros and one midpoint."""
    G = peak(q, 2 * m + 1)
    if m == 1:
        return -unit(q) / 2 - G / (1 - q) - q * q * G
    return -G / (1 - q) - power(q, m - 1) / 2


@lru_cache(None)
def templates(q, N):
    """For sorted, oriented inputs. Each row contains (cost, first impulse)."""
    m = N // 2
    D = (1 - q) / (1 + q)
    G = peak(q, N)
    u = 1 / (1 + q)
    slack = G - unit(q) / 2
    table = [(slack * (1 - q) / q, slack / q)]
    for i in range(1, N):
        if i <= m:
            table.append((value(q, i, N - i), block(q, i, N - i)))
        else:
            table.append((D, -u))
    table.append((slack * (1 - q) / q, -slack / q))
    if N % 2:
        table.extend([(G, bridge(q, m)), (G, -u)])
    return table


def decompose(q, b, flip=False):
    """Clipped baselines are in [0,1]. Reflect for the ascending alternative."""
    N = len(b)
    h = N // 2
    b = [1 - v if flip else v for v in b]
    ids = sorted(range(N), key=lambda i: -b[i])
    x = [1] + [b[i] for i in ids] + [0]
    w = [x[i] - x[i + 1] for i in range(N + 1)]
    if N % 2:
        # Pair the critical step with ANY larger step, not only h+1.
        # The last template is used only for (H,M,M) in dimension 3.
        w.extend([0, 0])
        for k in range(h + 1, N + 1):
            part = min(w[h], w[k])
            w[h] -= part
            w[k] -= part
            w[-1 if N == 3 and k == N else -2] += 2 * part
        ids.append(ids.pop(h))
    table = templates(q, N)
    cost = sum(v * y[0] for v, y in zip(w, table))
    amount = sum(v * y[1] for v, y in zip(w, table))
    return cost, tuple(ids), (-amount if flip else amount)


def start(q, b):
    """Input baselines may lie beyond [0,1]. Only the first one is corrected."""
    virtual = [min(1, max(0, v)) for v in b]
    g, ids, u = min(
        (decompose(q, virtual, f) for f in [False, True]), key=lambda z: z[0]
    )
    i = ids[0]
    return g, ids, u + virtual[i] - b[i]


def slope_box(q, N, alpha):
    """alpha is a shared first-hold slope. Integrator units, exact core."""
    u = pilot(q, N)
    z = u * (1 - q) / 2
    P = (1 + q) * u / 2
    baseline = (alpha - P + 1 - z) / (2 * (1 - z))
    if u == 0:
        lo, hi = q, unit(q)
    else:
        lo, hi = max(q, (alpha - 1) / u), min(1, (alpha + 1) / u)
    return baseline, lo / hi, hi


def teamscale(p, q, m, n):
    """Dual lower bound, unequal gain ratios, m,n >= 2."""

    def allowance(p, q, m, n):
        A = power(p, m - 1)
        B = power(q, n)
        if A >= B:
            return (B + p * A * (A - B) / (1 - A)) / (1 - B)
        return (B * (B - A) + p * A * (1 - B)) / ((1 - B) * (B - A + p * (1 - B)))

    return max(allowance(p, q, m, n), allowance(q, p, n, m))


def zero_game(q, N, alpha, actual, record=False):
    """Evaluate the exact terminal feedback using observations from a simulator."""
    G = peak(q, N)
    boxes = [slope_box(q, N, a) for a in alpha]
    b = [z[0] for z in boxes]
    cost, ids, u = start(q, b)
    tail = [boxes[i][:2] for i in ids]
    out = [None] * N
    log = []
    for j, i in enumerate(ids):
        if j > 0:
            u = lock(bounds, *tail[j], tail[j + 1 :], G)
        y = b[i] + u * actual[i] / boxes[i][2]
        out[i] = y
        bounds = update(bounds, y, G) if j else (y - G, y)
        if record:
            log.append((i, u, y, *bounds))
    return out, log


def cut_inverse(b, q, G, w):
    x = w + G - b
    return b + min(x / q, q * x)


def inverse(order, G, w):
    """For a fixed order, largest left edge with frontier <= w."""
    if not order:
        return w
    z = inverse(order[1:], G, w)
    return min(z, inverse(order[1:], G, cut_inverse(*order[0], G, z)))


def nearest(interval, b, q, tail, G, desired):
    """Minimum distance to a target impulse given the observed history."""
    low = frontier(tail, G, interval[0])
    high = cut_inverse(b, q, G, inverse(tail, G, interval[1]))
    assert low <= high
    return min(impulse(b, q, high), max(impulse(b, q, low), desired))
