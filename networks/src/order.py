"""Exact synthesis for path communication. Vertices and message IDs start at zero."""
from bisect import bisect_left
from collections import Counter, defaultdict
from itertools import pairwise


def graph(n, edges):
    if n < 2:
        raise ValueError('at least two vertices')
    e = {tuple(sorted(edge)) for edge in edges}
    if any(not 0 <= a < b < n for a, b in e):
        raise ValueError('invalid edge')
    return sorted(e)


def horizon(n, edges):
    e = graph(n, edges)
    if not set(pairwise(range(n))) <= set(e):
        raise ValueError('synchronization must include the communication path')
    end = list(range(n))
    for i, j in e:
        end[i] = max(end[i], j)
    return tuple(end)


def sizes(end):
    """Count live gaps grouped by first expiration, without expanding histories."""
    n = len(end)
    if n < 2 or end[-1] != n-1 or any(not i < end[i] < n for i in range(n-1)):
        raise ValueError('invalid horizons')
    # Before step j>0 each surviving gap has a j-1 boundary.
    # Track expiration of its other (possibly infinite) boundary.
    out = [1]
    others = Counter({n: 2})
    for j in range(1, n):
        others.pop(j-1, None)
        count = sum(others.values())
        out.append(count)
        others[end[j-1]] += count
    return out


def protocol(end):
    """Build in-order word by DFS and choose nearest surviving successor."""
    count = sizes(end)
    n = len(end)
    # Tuple (j, left expiry, right expiry, history as binary integer)
    stack = [(0, n, n, 0)]
    word = []
    ranks = defaultdict(list)
    while stack:
        entry = stack.pop()
        if len(entry) == 2:
            j, bits = entry
            ranks[j].append(len(word) + 1)
            word.append([j, bits])
            continue
        j, left, right, bits = entry
        if j >= n or min(left, right) < j:
            continue
        stack.extend([(j+1, end[j], right, bits*2+1), (j, bits),
                      (j+1, left, end[j], bits*2)])
    assert [len(ranks[j]) for j in range(n)] == count
    rows = []
    for j in range(n):
        layer = []
        for r in ranks[j]:
            row = {'rank': r}
            if j+1 < n:
                k = bisect_left(ranks[j+1], r)
                assert 0 < k < count[j+1]
                row['send'] = [k-1, k]
            layer.append(row)
        rows.append(layer)
    return {'end': list(end), 'sizes': count, 'height': len(word),
            'word': word, 'table': rows}


def eliminate(n, edges):
    """Reverse elimination works also when consecutive edges are absent."""
    parents = [dict() for _ in range(n)]
    for a, b in graph(n, edges):
        parents[b][a] = 1
    for j in reversed(range(n)):
        for a, x in parents[j].items():
            for b, y in parents[j].items():
                if a < b:
                    parents[b][a] = max(parents[b].get(a, 0), x+y)
    t = []
    for p in parents:
        t.append(max((t[a]+x for a, x in p.items()), default=0))
    return parents, t
