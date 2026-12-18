"""Supplementary exact corner and midpoint tests for all reachable words.

A finite family of experiments, separate from the continuum proof. All past
experiments that produce a given incoming letter can be combined with all
local observations for that letter. Componentwise conditional extrema at the
two nodes' knot times therefore give an exact peak on this finite family.
"""
from argparse import ArgumentParser
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import product
import sys

from control import check
from region import controller, minima


@dataclass(frozen=True)
class Response:
    incoming: int
    outgoing: int | None
    start: Q
    alpha: tuple
    second: tuple
    final_speed: tuple

    def speed(self, time):
        # Direct closed-form calculation independent of simulate.Motion.
        if time <= self.start:
            return tuple(time*x for x in self.alpha)
        dt = time-self.start
        if dt <= 1:
            return tuple(self.start*x + dt*y for x, y in zip(self.alpha, self.second))
        if dt <= 2:
            return tuple((2-dt)*x for x in self.final_speed)
        return (0, 0, 0)


def responses(p, i):
    start = 1+i*p.tau
    inner = (p.u-1, p.q*p.u+1)
    for j, entry in enumerate(p.table[i]):
        for k in (p.q, (p.q+1)/2, Q(1)):
            # Corners shared by all gains, plus corners for this gain alone.
            outer = (k*p.u-1, k*p.u+1)
            for alpha in sorted(set(product(inner, repeat=3)) | set(product(outer, repeat=3))):
                load = tuple(k*p.u-x for x in alpha)
                check(max(map(abs, load)) <= 1, 'impossible experiment')
                act = p.update(i, j, alpha)
                second = tuple(x+k*z for x, z in zip(alpha, act.increment))
                gain, estimate, word = p.identify(alpha, act, second)
                check((gain, estimate) == (k, load), 'identification')
                if entry:
                    t = sum((2*x >= p.c) << a for a, x in enumerate(alpha))
                    b = int(2*k > sum(act.interval)) ^ (t >= 4)
                    check(entry[min(t, 7-t)][b] == word, 'wrong word')
                else:
                    check(word is None, 'unexpected terminal word')
                end = tuple(start*x+y for x, y in zip(alpha, second))
                yield Response(j, word, start, alpha, second, end)


def conditional(layer, time, *, outgoing):
    by_word = defaultdict(list)
    for response in layer:
        key = response.outgoing if outgoing else response.incoming
        by_word[key].append(response.speed(time))
    return {w: (tuple((min(z), max(z)) for z in zip(*vs)), len(vs))
            for w, vs in by_word.items()}


def audit(item):
    cap, mass = item
    row, p = controller(cap, mass)
    check(row == cap, 'expected a minimal allocation')
    layers = [list(responses(p, i)) for i in range(len(cap)+1)]
    peak = Q(0)
    pairs = 0
    for n, left, right in zip(cap, layers, layers[1:]):
        times = sorted({layer[0].start + j for layer in (left, right) for j in range(3)})
        for time in times:
            before = conditional(left, time, outgoing=True)
            after = conditional(right, time, outgoing=False)
            check(set(before) == set(after) == set(range(n)), 'unreached letter')
            for w, (u, c) in before.items():
                v, d = after[w]
                if time == times[0]:
                    pairs += c*d
                for (lo, hi), (a, b) in zip(u, v):
                    peak = max(peak, hi-a, b-lo)
    check(peak <= p.S-3*p.gap/4, 'edge guarantee')
    return ('_'.join(map(str, row)), mass, sum(map(len, layers)), pairs, peak, (p.S-peak)/p.gap)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=3)
    opts = parser.parse_args()
    tests = [(row, mass) for depth in (1, 2, 3, 4, 5, 6, 10) for row in minima(depth)
             for mass in (Q(3)+Q(1, 10**40), Q(7, 2), Q(4), Q(5))]
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['letters', 'L', 'responses', 'pairs', 'peak', 'margin_over_gamma'])
    with ProcessPoolExecutor(opts.jobs) as pool:
        for result in pool.map(audit, tests):
            out.writerow(result)


if __name__ == '__main__':
    main()
