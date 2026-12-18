"""Check the converse encoding against controllers known to work.

Construct a complete Boolean assignment without a SAT solver. The only source
is a positive table. Use genuine alternating extrema for cuts and topological
heights for ordering. This exercises every variable family, including the
skipped intermediate layer, on nearby feasible instances.
"""
from functools import lru_cache
import gc
from itertools import product

from boxes import domains
from control import check, levels
from logic import AXES, END, GAINS, SIGNS, generate
from region import FRONT, table_for
from skip import ranges, skip


def trial(row, prefix, gap, masks):
    table = table_for(row)
    size = [len(x) for x in table[:prefix+1]]
    if masks:
        size[1] = len(masks)*2
    last = prefix+2 if gap else None
    level = [levels(table, a)[1] for a in AXES]

    def edge(i, s, t, b):
        return table[i][s][min(t, 7-t)][b ^ (t >= 4)]

    @lru_cache(None)
    def end(i, s, a, lower):
        vals = [level[a][i, s, z] for z in range(4 if i < END else 1)]
        return min(vals) if lower else max(vals)

    def order(i, a):
        return sorted(range(len(table[i])), key=lambda s: (end(i, s, a, 1), s))

    rank = tuple(tuple(order(END, a).index(x) for x in range(7)) for a in AXES)

    @lru_cache(None)
    def extremum(i, s, a, b, high):
        if i == END:
            return rank[a][s] + (1 - high)
        # Walk actual high (low) outcomes for a fixed alternating gain sequence.
        return (min if high else max)(
            extremum(i+1, edge(i, s, t, b), a, 1-b, high)
            for t in SIGNS if (((t >> a) & 1) ^ b) == high)

    @lru_cache(None)
    def box(i, s, t):
        def point(u, a):
            b = ((t >> a) & 1) ^ u
            return extremum(i+1, edge(i, s, t, b), a, 1-b, u)
        return tuple(tuple(point(u, a) for a in AXES) for u in GAINS)

    # Translate new state numbers to physical table rows. Split root histories
    # when required, and otherwise number outgoing letters in first-use order.
    labels = {0: [0]}
    positive = {('true',)}
    for i in range(prefix):
        split = i == 0 and masks
        active = masks if split else SIGNS
        next_labels = labels[i+1] = []
        for j, t in product(range(size[i]), active):
            pair = []
            for b in GAINS:
                dest = edge(i, labels[i][j], t, b)
                if split or dest not in next_labels:
                    next_labels.append(dest)
                x = len(next_labels)-1 if split else next_labels.index(dest)
                pair.append(x)
                positive.add(('send', i, j, t, b, x))
                for y in range(len(next_labels)):
                    positive.add(('seen', i, j, t, b, y))
                if i:
                    for a in AXES:
                        positive.add(('branch', i, a, j, b, ((t >> a) & 1) ^ b, x))
            positive.add(('choice', i, j, t, *pair))
            positive.add(('pair', i, t, *pair))
        if not split:
            next_labels += [x for x in range(size[i+1]) if x not in next_labels]
        check(len(next_labels) == size[i+1], 'bad relabelling')

    if gap:
        labels[last] = order(last, 0)
        options = ranges(rank, last)
        for j, t, g in product(range(size[prefix]), SIGNS, GAINS):
            parent = labels[prefix][j]
            child = edge(prefix, parent, t, g)
            for w in SIGNS:
                pair = tuple(labels[last].index(edge(prefix+1, child, w, h)) for h in GAINS)
                positive.add(('possible', last, w, *pair))
                positive.add(('use', prefix, j, t, g, w, *pair))
                for a in AXES:
                    u = ((t >> a) & 1) ^ g
                    h = u ^ ((w >> a) & 1)
                    positive.add(('child', j, t, g, a, h, pair[h]))
                    positive.add(('group', j, a, g, h, u, pair[h]))
        for j, t in product(range(len(table[last])), SIGNS):
            left, right = box(last, labels[last][j], t)
            selected = [z for z, (lo, hi) in enumerate(options[t])
                        if all(lo[a] <= left[a] <= right[a] <= hi[a] for a in AXES)]
            check(selected, 'no containing box')
            positive.add(('option', last, j, t, selected[0]))
        f = skip(rank, tuple(size), len(table[last]), masks)
    else:
        f = generate(rank, tuple(size), levels=(0, 1, 2), fixed_masks=masks)
    for i in range(min(prefix, 2)+1):
        available = domains(rank, END-i)
        for j, t in product(range(size[i]), masks if (masks and i == 0) else SIGNS):
            z = available[min(t, 7-t)].index(box(i, labels[i][j], t))
            positive.add(('box', i, j, t, z))

    def value(key):
        typ = key[0]
        if typ == 'order':
            _, i, a, x, y, low = key
            return (end(i, labels[i][x], a, low), x) < (end(i, labels[i][y], a, low), y)
        if typ == 'R':
            _, i, a, x, y, _ = key
            # Strict separation of ALL positions implies both comparison types.
            return end(i, labels[i][x], a, 1) > end(i, labels[i][y], a, 0)
        if typ == 'bound':
            _, i, j, a, b, high, k = key
            return extremum(i, labels[i][j], a, b, high) >= k
        if typ == 'cut':
            _, i, j, t, a, high, k = key
            return box(i, labels[i][j], t)[high][a] >= k
        if typ not in ('true', 'send', 'seen', 'branch', 'choice', 'pair', 'box',
                       'possible', 'use', 'child', 'group', 'option'):
            raise ValueError(f'unknown variable {typ}')
        return key in positive

    check(positive <= f.ids.keys(), 'true key missing from formula')
    assignment = [False] * (1+len(f.ids))
    for key, j in f.ids.items():
        assignment[j] = value(key)
    for number, c in enumerate(f.clauses, 1):
        if not any(assignment[abs(v)] == (v > 0) for v in c):
            lookup = {j: name for name, j in f.ids.items()}
            raise ValueError((row, prefix, gap, masks, number, [(v, lookup[abs(v)]) for v in c]))
    return len(f.ids), len(f.clauses)


def audit():
    partial = (0, 1, 2, 3)
    for row in FRONT[1:]:
        for prefix, gap, masks in [(2, False, ()), (3, False, ()), (3, False, partial),
                                   (1, True, (0,)), (1, True, (2,)),
                                   (2, True, ()), (2, True, partial)]:
            gc.collect()
            nv, nc = trial(row, prefix, gap, masks)
            yield ('_'.join(map(str, row)), prefix, prefix+2 if gap else '-',
                   ''.join(map(str, masks)) or 'all', nv, nc)


if __name__ == '__main__':
    print('table,prefix,next_bounded,root_masks,variables,clauses')
    for result in audit():
        print(*result, sep=',', flush=True)
