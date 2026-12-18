"""Independent path certificate checks. No synthesis imports."""
from itertools import product


def check(edges, cert):
    rows = cert['table']
    n = len(rows)
    reached = [set() for _ in rows]
    comparisons = set()
    for bits in product(range(2), repeat=n):
        trajectory = []
        s = 0
        for i, b in enumerate(bits):
            assert 0 <= s < len(rows[i])
            reached[i].add(s)
            a = rows[i][s]
            trajectory.append(a['rank'])
            if i < n-1:
                assert len(a['send']) == 2
                s = a['send'][b]
        for i, j in edges:
            if bits[i] != bits[j]:
                x, y = (i, j) if bits[i] else (j, i)
                assert trajectory[x] < trajectory[y], (bits, i, j, trajectory)
                comparisons.add((trajectory[x], trajectory[y]))
    assert [len(a) for a in reached] == cert['sizes'] == list(map(len, rows))
    m = cert['height']
    assert sorted(r['rank'] for layer in rows for r in layer) == list(range(1, m+1))
    assert all((i, i+1) in comparisons for i in range(1, m))
    # Check the lower chain against the *original* synchronization edges.
    word = cert['word']
    assert len(word) == m
    assert [sum(x[0] == j for x in word) for j in range(n)] == cert['sizes']
    for (i, a), (j, b) in zip(word, word[1:]):
        assert 0 <= a < 2**i and 0 <= b < 2**j
        if i < j:
            assert (i, j) in edges and b >> (j-i-1) == 2*a+1
        else:
            assert (j, i) in edges and a >> (i-j-1) == 2*b
    return len(comparisons)


def full(n, edges):
    """Uncompressed prefix DAG, distinct path lengths for each layer weight."""
    before = {h: [] for i in range(n) for h in product((0, 1), repeat=i)}
    for i, j in edges:
        for h in product((0, 1), repeat=j):
            x, y = (h[:i], h) if h[i] else (h, h[:i])
            before[y].append(x)
    labels = {}
    for h in sorted(before, key=lambda h: h+(.5,)):
        score = [0]*(n+1)
        for p in before[h]:
            score = list(map(max, score, labels[p]))
        score[len(h)] += 1
        score[-1] += 1
        labels[h] = score
    return labels, list(map(max, zip(*labels.values())))


def high(labels, counts):
    """Direct reconstruction of the older posthigh rule."""
    n = len(counts)
    level = {h: c[len(h)]-1 for h, c in labels.items()}
    table = [[[-1, -1] for _ in range(k)] for k in counts[:-1]]
    for h, v in level.items():
        if h:
            a = table[len(h)-1][level[h[:-1]]]
            a[h[-1]] = max(a[h[-1]], v)
    return table
