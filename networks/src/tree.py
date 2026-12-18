"""Exact thresholds and a local protocol on rooted out-trees."""
from bisect import bisect_left
from .order import eliminate, graph


def parameters(tree, edges):
    n = len(tree)
    if tree[0] != -1 or any(not 0 <= tree[j] < j for j in range(1, n)):
        raise ValueError('expected parent indices in topological order')
    edges = graph(n, edges)
    if not {(tree[j], j) for j in range(1, n)} <= set(edges):
        raise ValueError('all communication edges must be constrained')
    p, t = eliminate(n, edges)
    counts, w = [1], [0]*n
    gaps = [{-1: 2}]
    for j in range(1, n):
        i = tree[j]
        if not set(p[j])-{i} <= p[i].keys():
            raise ValueError('cross-branch synchronization makes improvement impossible')
        # Group candidate gaps by the endpoint other than the parent.
        live = {k: x for k, x in gaps[i].items() if k == -1 or k in p[j]}
        counts.append(sum(live.values()))
        live[i] = counts[-1]
        gaps.append(live)
    for j in reversed(range(n)):
        for i, d in p[j].items():
            w[i] = max(w[i], w[j]+d)
    assert w[0] == max(t)
    return p, w, counts


def synthesize(tree, edges):
    p, w, counts = parameters(tree, edges)
    m = 2*w[0]+1
    layers = []
    # Each gap boundary stores (physical vertex, assigned rank).
    gaps = []
    for j, i in enumerate(tree):
        layer, new = [], []
        for left, right in (gaps[i] if j else [(None, None)]):
            if any(a and a[0] not in p[j] for a in (left, right)):
                continue
            lo, hi = w[j]+1, m-w[j]
            if left:
                lo = max(lo, left[1]+p[j][left[0]])
            if right:
                hi = min(hi, right[1]-p[j][right[0]])
            assert lo <= hi
            r = (lo+hi)//2
            layer.append({'rank': r, 'send': {}})
            new.extend([(left, (j, r)), ((j, r), right)])
        assert len(layer) == counts[j]
        layers.append(layer)
        gaps.append(new)
        if j:
            target = [row['rank'] for row in layer]
            for row in layers[i]:
                k = bisect_left(target, row['rank'])
                assert 0 < k < len(target)
                row['send'][j] = [k-1, k]
    return {'sizes': counts, 'height': m, 'table': layers}
