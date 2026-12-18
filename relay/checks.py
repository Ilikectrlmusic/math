"""Small acceptance and rejection tests, plus a check of recorded aggregate counts."""
import argparse
import json
from collections import Counter
from csv import DictReader
from fractions import Fraction as Q
from graphlib import CycleError
from hashlib import sha256
from pathlib import Path
import subprocess

from control import check, Policy, read_table
from families import cases
from logic import HERE
from lrat import verify
from region import controller, feasible


def read(name):
    with (HERE/'results'/name).open(encoding='ascii', newline='') as f:
        return list(DictReader(f))


def records():
    p, h = read('proofs.csv'), read('lrat.csv')
    names = [f'{tag}-{i:02d}' for tag, i in cases()]
    check(len(names) == len(set(names)) == 141, 'case names')
    check(Counter(tag for tag, _ in cases()) ==
          dict(xx7x=47, x68x=13, **{'478x': 13, '46xx': 15, '469x': 2, 'x6x7': 47, '46x8': 4}),
          'case counts')
    check([r['case'] for r in p] == [r['case'] for r in h] == names, 'proof order')
    check([r['derivations'] for r in p] == [r['derivations'] for r in h], 'step counts')
    check({f.stem for f in (HERE/'proofs').glob('*.xz')} == set(names), 'missing or extra file')
    for r in p:
        path = HERE/'proofs'/(r['case'] + '.xz')
        check(sha256(path.read_bytes()).hexdigest() == r['proof_sha256'], f'digest of {path}')

    def sums(rows, *cols):
        return tuple(sum(int(r[k]) for r in rows) for k in cols)

    check(sums(p, 'variables', 'clauses', 'core', 'derivations') ==
          (3117948, 31924790, 1654523, 626767), 'formula or proof counts')
    check(sums(h, 'unit_hints') == (32750717,), 'hint count')
    pos = read('positive.csv')
    check(len(pos) == 35 and sums(pos, 'variables', 'clauses') == (898450, 9700868), 'positive tests')
    sim = read('simulation.csv')
    check(len(sim) == 48 and sums(sim, 'paths', 'plants', 'ties', 'singleton_intervals',
                                 'conditioned', 'extra_zero_tests') ==
          (4656, 26384, 2442, 1635, 4971, 332), 'path counts')
    for r in sim:
        L = Q(r['L'])
        check(3 < L <= 5 and 0 < Q(r['physical_gap_bound']) <= Q(r['S'])-Q(r['max_physical_peak']),
              'sample bound')
        check(Q(r['max_command']) < 3*L, 'sample command')
    red, raw = read('cuts.csv'), read('cuts_raw.csv')
    check(len(red) == len(raw) == 14, 'depth counts')
    for x, y in zip(red, raw):
        check(all(x[z] == y[z] for z in x if z != 'representatives'), 'raw depth counts')


def expect_failure(call, exc=ValueError):
    try:
        call()
    except exc:
        return
    raise ValueError('incorrect acceptance')


def local():
    check(not feasible((4, 6, 7, 7, 7)) and not feasible((4, 6, 9, 9, 7)), 'forbidden prefix')
    check(feasible((4, 7, 9, 7, 7)) and not feasible((4, 7, 9, 7, 7, 7)), 'exception and tail')
    check(controller((12,)*8, Q(4))[0] == (4, 6, 7, 7, 8, 8, 8, 8), 'large budgets')
    for bad in [(), (0,), (-1, 1), (4, 6.5), (4, True)]:
        expect_failure(lambda: feasible(bad))
    t = read_table('4')
    for mass in (3, Q(51, 10)):
        expect_failure(lambda: Policy(t, mass))
    old = json.loads((HERE/'results'/'previous_4_6.json').read_text(encoding='ascii'))
    previous = tuple(tuple(tuple(map(tuple, r['pairs'])) for r in layer) for layer in old['table'])
    old_p = Policy(previous, 4)
    new_p = Policy(read_table('4_6'), 4)
    check(old_p.heights == (13, 15, 15) and new_p.heights == (9, 11, 9), 'two-hop heights')
    check(Q('16.0106') < new_p.gap/old_p.gap < Q('16.0107'), 'two-hop comparison')
    # The worked example in the audit booklet, page 7.
    check((new_p.S, new_p.gap, new_p.u, new_p.delta, new_p.tau) ==
          (Q(24, 11), Q(15, 82544), Q(1363, 5628), Q(3, 7504), Q(5, 5282816)), 'example')
    a = new_p.update(0, 0, (Q(0),)*3)
    check(a.mask == 0 and a.pair == (1, 3) and
          new_p.F[a.position] == (Q(15, 1876), Q(-9, 268), Q(0)), 'example letter')
    check(a.increment == (Q(2771, 5628), Q(2537, 5628), Q(1363, 2814)), 'example move')
    check(new_p.identify((Q(0),)*3, a, tuple(x/2 for x in a.increment)) ==
          (Q(1, 2), (Q(1363, 11256),)*3, 1), 'example identification')
    p = Policy(t, 5)
    expect_failure(lambda: p.update(0, 0, (9, 9, 9)))
    # Force a directed 2-cycle by using the same letter on opposite sides.
    row = ((0, 0), *t[0][0][1:])
    expect_failure(lambda: Policy(((row,), t[-1]), 4), CycleError)
    p.F[0, 0, 0] = (Q(100),)*3
    expect_failure(p.certify)
    base = [(1,), (-1,)]
    check(verify(base, 1, [b'3 0 1 2 0']) == (1, 2), 'LRAT sanity')
    for data in ([], [b'3 0 1 0'], [b'3 0 -1 0'], [b'3 0 3 0'], [b'3 1 -1 0 2 0']):
        expect_failure(lambda: verify(base, 1, data))
    expect_failure(lambda: verify([(1, 2)], 2, [b'2 0 1 0']))


def grid_example():
    from boxes import first, closure, step, CLASSES
    from logic import orders
    rank = orders()[0]
    expected = [
        ([67, 63, 41, 53], [67, 63, 41, 53], []),
        ([31, 22, 41, 19], [31, 21, 41, 18], [174, 102, 297, 55]),
        ([20, 22, 18, 10], [20, 21, 18, 10], [95, 102, 81, 24]),
        ([13, 2, 18, 5], [13, 2, 18, 5], [54, 3, 81, 12]),
        ([1, 2, 1, 1], [1, 2, 1, 1], [1, 3, 1, 1]),
        ([0]*4, [0]*4, [0]*4),
    ]
    single = first(rank)
    for h, counts in enumerate(expected, 1):
        full, options = step(rank, h)
        check(tuple(list(map(len, x)) for x in (full, single, options or [])) == counts,
              'example grid sizes')
        if h == 5:
            check(full[0] == {(3, 3, 4)}, 'example last point')
        single = [set.intersection(*(closure(t, s) & closure(t, 7-s) for t in single))
                  for s in CLASSES]


def test_rup(checker):
    # Four incompatible binary clauses. Empty is not immediately RUP.
    formula = 'p cnf 2 4\n1 2 0\n-1 2 0\n1 -2 0\n-1 -2 0\n'
    cases = [
        (formula + '1 0\n0\n', True),
        (formula + '0\n', False),
        (formula + '1 0\n', False),
        (formula + '1 0\n0\n0\n', False),
        (formula + '3 0\n0\n', False),
        (formula.replace('-1 -2 0', '1 2 0') + '1 0\n0\n', False),
        ('p cnf 1 2\n1 0\n-1 0\n0\n', True),
        ('p cnf 1 1\n1 -1 0\n0\n', False),
        ('p cnf 1 1\n1 1 0\n-1 0\n0\n', False),
        ('p cnf 2 0\n1 2 0\n0\n', False),
    ]
    for data, ok in cases:
        result = subprocess.run([checker], input=data, text=True, capture_output=True)
        check(result.returncode == (0 if ok else 1), f'wrong RUP verdict {data!r}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--checker', type=Path)
    opts = parser.parse_args()
    local()
    records()
    grid_example()
    if opts.checker:
        test_rup(opts.checker.resolve())
    print('OK: controls, rejection tests, aggregate counts and compact proof hashes')
