import csv
import json
import sys
from itertools import product
from pathlib import Path

from .order import eliminate, protocol
from .check_order import check, full, high


def sparse(end):
    return {(i, j) for i, e in enumerate(end[:-1]) for j in (i+1, e)}


def audit(limit):
    for name, end in [('five', (2,4,3,4,4)), ('ring', (4,2,3,4,4)),
                      ('diamond', (2,3,3,3))]:
        obj = protocol(end)
        obj['edges'] = sorted(sparse(end))
        check(set(obj['edges']), obj)
        Path(f'results/{name}.json').write_text(json.dumps(obj, indent=2)+'\n')
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['n','horizons','bit_vectors','old_conflict','high_diff','max_m'])
    for n in range(2, limit+1):
        count = conflicts = discrepant = largest = 0
        for e in product(*(range(i+1, n) for i in range(n-1))):
            end = e+(n-1,)
            obj = protocol(end)
            edges = sparse(end)
            check(edges, obj)
            labels, optimum = full(n, edges)
            assert obj['sizes']+[obj['height']] == optimum, end
            _, t = eliminate(n, edges)
            assert 2*max(t)+1 == optimum[-1], end
            send = [[r['send'] for r in layer] for layer in obj['table'][:-1]]
            tab = high(labels, optimum[:-1])
            if tab != send:
                if not discrepant:
                    print('posthigh differs', end, file=sys.stderr)
                discrepant += 1
            conflicts += any(h and tab[len(h)-1][labels[h[:-1]][len(h)-1]-1][h[-1]]
                             != labels[h][len(h)]-1 for h in labels)
            largest = max(largest, optimum[-1])
            count += 1
        writer.writerow([n, count, count*2**n, conflicts, discrepant, largest])
        sys.stdout.flush()


if __name__ == '__main__':
    audit(int(sys.argv[1]) if len(sys.argv) > 1 else 8)
