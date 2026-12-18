"""Independent tree check by unrolling all bits, with no fill or gap logic."""
from itertools import product
from collections import defaultdict
from .tree import synthesize


def audit(tree, edges):
    n = len(tree)
    obj = synthesize(tree, edges)
    rows = obj['table']
    before = defaultdict(set)
    reached = [set() for _ in rows]
    for b in product(range(2), repeat=n):
        r, h, messages = [], [], [0]*n
        for j, i in enumerate(tree):
            history = h[i][1]+(b[i],) if j else ()
            h.append((j, history))
            m = messages[j]
            reached[j].add(m)
            row = rows[j][m]
            r.append(row['rank'])
            for child, tab in row['send'].items():
                assert tree[child] == j
                messages[child] = tab[b[j]]
        for a, c in edges:
            if b[a] != b[c]:
                x, y = (a, c) if b[a] else (c, a)
                assert 1 <= r[x] < r[y] <= obj['height']
                before[h[y]].add(h[x])
                before[h[x]]
    labels = {}
    while before:
        layer = [v for v, parents in before.items() if parents <= labels.keys()]
        assert layer
        for v in layer:
            s = [0]*(n+1)
            for u in before.pop(v):
                s = list(map(max, s, labels[u]))
            s[v[0]] += 1
            s[-1] += 1
            labels[v] = s
    optimum = list(map(max, zip(*labels.values())))
    assert optimum == obj['sizes']+[obj['height']], (tree, edges, obj, optimum)
    assert list(map(len, reached)) == optimum[:-1]
    return obj


def cases(n):
    for parents in product(*(range(j) for j in range(1, n))):
        tree = (-1,)+parents
        base = [(tree[j], j) for j in range(1, n)]
        extra = []
        for i, j in base:
            while i:
                i = tree[i]
                extra.append((i, j))
        for flags in product(range(2), repeat=len(extra)):
            yield tree, base+[e for e, b in zip(extra, flags) if b]


if __name__ == '__main__':
    import sys
    print('n,instances,bit_vectors,max_m')
    for n in range(2, 1+int(sys.argv[1])):
        mx = 0
        for k, (tree, edges) in enumerate(cases(n), 1):
            mx = max(mx, audit(tree, edges)['height'])
        print(n, k, k*2**n, mx, sep=',', flush=True)
