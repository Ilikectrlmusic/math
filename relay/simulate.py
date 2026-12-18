"""Deterministic exact-arithmetic tests, separate from the uniform proof."""
from argparse import ArgumentParser
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction as Q
from random import Random
from pathlib import Path
import csv
import sys

from control import AXES, HERE, Policy, check, read_table


def add_scaled(v, dt, a):
    return tuple(x + dt*y for x, y in zip(v, a))


def norm(v):
    return max(map(abs, v))


def distance(v, w):
    return max(abs(x-y) for x, y in zip(v, w))


def accel(k, load, command):
    return tuple(k*u-x for x, u in zip(load, command))


ZERO = (Q(0),) * 3


@dataclass(frozen=True)
class Motion:
    # A list of (time, velocity, acceleration) entries, including the initial one.
    knots: tuple
    ideal: tuple
    peak_input: Q
    word: int | None

    def velocity(self, t):
        for time, speed, slope in reversed(self.knots):
            if time <= t:
                return add_scaled(speed, t-time, slope)
        raise ValueError('time before start')


def plant(p, i, incoming, k, load, visits):
    """Physical simulation. Only the plant and the test assertions get k and load."""
    check(p.q <= k <= 1 and norm(load) <= 1, 'out-of-domain plant')
    u0 = (p.u,) * 3
    alpha = accel(k, load, u0)
    t1 = 1 + i*p.tau
    first = add_scaled(ZERO, t1, alpha)
    v1 = add_scaled(ZERO, Q(1), alpha)
    action = p.update(i, incoming, v1)
    u1 = add_scaled(u0, 1, action.increment)
    actual = accel(k, load, u1)
    sample = add_scaled(first, p.tau/2, actual)
    secant = tuple((x-y)*2/p.tau for x, y in zip(sample, first))
    khat, xhat, word = p.identify(v1, action, secant)
    check((khat, xhat) == (k, load), 'identification error')
    check(t1+p.tau/2 < 1+(i+1)*p.tau, 'late word')
    t2, t3 = t1+1, t1+2
    v2 = add_scaled(first, 1, actual)
    u2, u3 = p.stop(khat, xhat, v2)
    brake, hold = accel(k, load, u2), accel(k, load, u3)
    final = add_scaled(v2, 1, brake)
    check(final == hold == ZERO and t3 < 4, 'rest or horizon')
    peak_input = max(map(norm, (u0, u1, u2, u3)))
    check(peak_input <= 200/p.q, 'actuator limit')
    ideal = add_scaled(tuple(2*x for x in alpha), k, action.nominal)
    check(norm(ideal) < 3 and norm(alpha) < 2, 'ideal velocity')
    a, b = action.interval
    visits['zero'] += int(not any(action.nominal))
    visits['single'] += int(a == b)
    visits['tie'] += int(a != b and 2*k == a+b)
    visits['interior'] += int(a < k < b)
    visits['conditioned'] += int((a, b) != (p.q, 1))
    visits['plants'] += 1
    knots = ((Q(0), ZERO, alpha), (t1, first, actual), (t2, v2, brake), (t3, final, hold))
    return Motion(knots, (alpha, ideal), peak_input, word)


def test_edge(p, before, after):
    """Absolute differences of affine velocities peak at the union of knot times."""
    exact = max(distance(x, y) for x, y in zip(before.ideal, after.ideal))
    check(exact <= p.G, 'nominal edge bound')
    grid = sorted({t for plan in (before, after) for t, _, _ in plan.knots} | {Q(4)})
    peak = max(distance(before.velocity(t), after.velocity(t)) for t in grid)
    check(peak <= p.S-3*p.gap/4, 'physical edge bound')
    return peak


def opposite_load(mask):
    return tuple(Q(-1 if (mask >> a) & 1 else 1) for a in AXES)


def scenarios(p, seed, samples):
    n = p.depth + 1
    rng = Random(seed)
    for t in range(8):
        # Exact pilot saturation, opposite exterior parameters on successive nodes.
        yield [(Q(1) if i % 2 == 0 else p.q, opposite_load(t ^ (7*(i % 2)))) for i in range(n)]
        # An identical observation with either gain endpoint, plus midpoint ties.
        for parity in range(3):
            path = []
            for i in range(n):
                k = (p.q, (p.q+1)/2, Q(1))[(i+parity) % 3]
                s = opposite_load(t ^ (7*(i % 2)))
                alpha = tuple(p.c/2-x*(1-(1-p.q)*p.u/2) for x in s)
                path.append((k, tuple(k*p.u-x for x in alpha)))
            yield path
    # When the pilot is nonzero, two loads of opposite extrema pin down k.
    yield [((p.q+1)/2, (Q(-1), Q(1), Q(0))) for _ in range(n)]
    for _ in range(samples):
        path = []
        for _ in range(n):
            k = p.q+(1-p.q)*Q(rng.randrange(101), 100)
            load = tuple(Q(rng.randrange(-100, 101), 100) for _ in AXES)
            path.append((k, load))
        yield path


def test_policy(p, samples):
    visits = Counter()
    paths = 0
    peak = actuator = Q(0)
    for pars in scenarios(p, seed=1729, samples=samples):
        word, prev = 0, None
        for i, (k, load) in enumerate(pars):
            motion = plant(p, i, word, k, load, visits)
            actuator = max(actuator, motion.peak_input)
            if prev is not None:
                peak = max(peak, test_edge(p, prev, motion))
            word, prev = motion.word, motion
        paths += 1
        check(word is None, 'unexpected terminal word')
    check(visits['tie'] and visits['interior'], 'missing midpoint tests')
    if p.u:
        check(visits['single'] and visits['conditioned'], 'missing degenerate intervals')
    # Force a zero increment at a reachable terminal state. This exercises
    # the excitation rule separately, without changing a policy's offsets.
    i = p.depth
    for j in range(len(p.table[i])):
        alpha = tuple((p.c+f*(1+p.q)/2)/2 for f in p.F[i, j, 0])
        k = (1+p.q)/2
        local = Counter()
        motion = plant(p, i, j, k, tuple(k*p.u-x for x in alpha), local)
        check(local['zero'] == 1, 'missing zero-increment test')
        actuator = max(actuator, motion.peak_input)
    return [paths, visits['plants'], visits['tie'], visits['single'], visits['conditioned'],
            len(p.table[i]), str(peak), str(actuator)]


def cases():
    for path in sorted((HERE/'tables').glob('*.json')):
        yield path.stem, 0
    for extra in (1, 2, 6):
        yield '4_6_7_7', extra


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--samples', type=int, default=64, help='additional random paths per case')
    parser.add_argument('--bounds', action='store_true', help='only check policy certificates')
    args = parser.parse_args()
    check(args.samples >= 0, 'negative sample count')
    out = csv.writer(sys.stdout, lineterminator='\n')
    head = ['letters', 'L', 'h0', 'h1', 'h2', 'S', 'nominal_gap', 'tau', 'physical_gap_bound']
    if not args.bounds:
        head += ['paths', 'plants', 'ties', 'singleton_intervals', 'conditioned',
                 'extra_zero_tests', 'max_physical_peak', 'max_command']
    out.writerow(head)
    for name, extra in cases():
        table = read_table(name, extra)
        for mass in (Q(3)+Q(1, 10**40), Q(7, 2), Q(4), Q(5)):
            p = Policy(table, mass)
            row = ['_'.join(str(len(layer)) for layer in table[1:]), mass, *p.heights,
                   p.S, p.gap, p.tau, 3*p.gap/4]
            out.writerow(row if args.bounds else row+test_policy(p, args.samples))


if __name__ == '__main__':
    main()
