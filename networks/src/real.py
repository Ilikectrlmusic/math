"""Exact rational peak for full ancestor messages in the sharp-envelope range."""
from fractions import Fraction as Q
from .order import eliminate, graph


def reachable(n, arcs):
    ancestors = [set() for _ in range(n)]
    for i, j in sorted(arcs):
        if not 0 <= i < j < n:
            raise ValueError('arcs must follow the topological order')
        ancestors[j].update(ancestors[i] | {i})
    return ancestors


def frontier(n, edges, arcs=None):
    p, t = eliminate(n, edges)
    if {v for e in edges for v in e} != set(range(n)):
        raise ValueError('isolated vertices excluded')
    if arcs is not None:
        ancestors = reachable(n, arcs)
        if any(not p[j].keys() <= ancestors[j] for j in range(n)):
            return None
    # q<1/3. Larger exponent always wins, then larger distance.
    power, d, a, b = max((t[i]+2*x-1, x, i, j)
                          for j, col in enumerate(p) for i, x in col.items())
    return p, t, (power, d, a, b)


def optimum(n, edges, L=4, arcs=None, exponent_limit=100000):
    edges = graph(n, edges)
    q = Q(1, 1)/L
    if not Q(1, 5) <= q < Q(1, 3):
        raise ValueError('this exact solver uses 3 < L <= 5')
    S = 8*(1-q)/(3-q)
    f = frontier(n, edges, arcs)
    if f is None:
        return dict(G=S, S=S, gain=Q(0))
    p, t, (power, d, i, j) = f
    if power > exponent_limit:
        raise OverflowError('use frontier() for symbolic exponents')
    omega = (3-q)/(1+q)
    C = omega*(1-q**(2*d-1))/((1-q)*q**power)
    G = max(Q(2), S*C/(1+C))
    A = (1-q)*(4-G)
    s0 = A/(1+q)
    s = [s0+(2*s0-G)*(q**(-k)-1)/(1-q) for k in t]
    return dict(G=G, S=S, gain=S-G, critical=(i,j), power=power, distance=d,
                parents=p, t=t, s=s, q=q, A=A)


def target(sol, j, y):
    """Small endpoint relative to c. Only filled parents are read from y."""
    q, G, A = (sol[k] for k in ('q', 'G', 'A'))
    low = -sol['s'][j]
    high = -low
    for i, d in sol['parents'][j].items():
        a, b = y[i]-G, -y[i]-G
        for _ in range(d-1):
            a = max(A+q*a, (a+A)/q)-G
            b = max(A+q*b, (b+A)/q)-G
        low, high = max(low, a), min(high, -b)
    top = max(A+q*low, (low+A)/q)
    assert top <= high
    return low, top
