"""Decide the path capacity region and materialize one of its positive witnesses."""
from argparse import ArgumentParser
from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import product
from math import prod

from control import Policy, check, levels, read_table

# Minimal five-link budgets. The first row extends the four-link table.
FRONT = (
    (4, 6, 7, 7, 8),
    (4, 8, 8, 7, 7),
    (5, 7, 8, 7, 7),
    (4, 7, 9, 7, 7),
    (5, 6, 9, 8, 7),
    (4, 6, 10, 9, 7),
)
HEIGHTS = ((31, 31, 27), (41, 43, 41), (41, 41, 43),
           (43, 37, 41), (41, 43, 43), (37, 45, 45))
INDIVIDUAL = (4, 6, 7, 7, 7)
# None indicates a free layer. Unlike FRONT these are upper bounds.
EXCLUDED = (
    (None, None, 7, None, 7), (None, 6, 8, None, 7), (4, 7, 8, None, 7),
    (4, 6, 9, None, 7), (None, 6, None, 7, 7), (4, 6, None, 8, 7),
)


def minima(depth):
    check(type(depth) is int and depth > 0, 'the path must have at least one edge')
    if depth <= 4:
        return (FRONT[0][:depth],)
    return tuple(row + (8,) * (depth - 5) for row in FRONT)


def requirements(capacity):
    """Necessary thresholds, conditional on the first, second and fifth budgets."""
    d = len(capacity)
    check(d and all(type(x) is int and x >= 1 for x in capacity),
          'expected a nonempty list of positive integer alphabet sizes')
    need = list(INDIVIDUAL[:d]) + [8] * max(0, d-5)
    if d >= 5 and capacity[4] == 7:
        a, b = capacity[:2]
        r = max(0, 7 + (a == 4) - b)
        if a >= 4 and b >= 6:
            need[2] = 8 + r
            need[3] = 7 + r * (b == 6)
    return tuple(need)


def dominates(budget, row):
    return len(budget) == len(row) and all(x >= y for x, y in zip(budget, row))


def feasible(capacity):
    return dominates(capacity, requirements(capacity))


def table_for(row):
    """Input must be a minimal allocation. Return the actual table, including tail."""
    check(row in minima(len(row)), 'a minimal allocation is required')
    base = row[:4] if row[:5] == FRONT[0] else row[:5]
    return read_table('_'.join(map(str, base)), len(row)-len(base))


def controller(capacity, mass_ratio):
    """Choose the least-sum then least-product witness that fits the supplied budgets."""
    check(feasible(capacity), 'strict improvement is impossible for these budgets')
    usable = (r for r in minima(len(capacity)) if dominates(capacity, r))
    selected = min(usable, key=lambda r: (sum(r), prod(r), r))
    return selected, Policy(table_for(selected), mass_ratio)


def verify():
    """Three equivalent descriptions over all distinct integer comparisons."""
    # All predicates are constant on [max threshold, infinity) in each coordinate.
    # d=6 additionally checks a generic tail letter. Multiple tails form a conjunction.
    largest = tuple(map(max, zip(*FRONT))) + (8,)
    total = 0
    for d in range(1, 7):
        rows = minima(d)
        for cap in product(*(range(1, z+1) for z in largest[:d])):
            total += 1
            lower = dominates(cap, INDIVIDUAL[:d] + (8,)*max(0, d-5))
            if d >= 5:
                lower = lower and not any(all(y is None or x <= y for x, y in zip(cap, bad))
                                          for bad in EXCLUDED)
            upper = any(dominates(cap, r) for r in rows)
            check(lower == upper == feasible(cap), f'disagreement at {cap}')
        for r in rows:
            check(sum(dominates(r, t) for t in rows) == 1, 'not minimal')
            table = table_for(r)
            check(tuple(map(len, table[1:])) == r, 'table and region disagree')
            heights = tuple(levels(table, a)[0] for a in range(3))
            if d == 5:
                check(heights == HEIGHTS[FRONT.index(r)], 'printed path lengths')
        bits = min(sum((n-1).bit_length() for n in t) for t in rows)
        check(bits == 3*d-1, 'bits')
    check([r for r in FRONT if sum(r) <= 32] == [FRONT[0]], 'sum')
    check([r for r in FRONT if prod(r) <= 9408] == [FRONT[0]], 'product')
    check(sorted(map(sum, FRONT[1:])) == [34, 34, 34, 35, 36], 'conditional sum')
    check([r for r in FRONT[1:] if prod(r) <= 12348] == [FRONT[3]], 'conditional product')
    check((sum(FRONT[0]), prod(FRONT[0]), prod(FRONT[3])) == (32, 9408, 12348), 'cost')
    print(f'OK: {total} clipped budget vectors, 6 minimal five-link allocations, costs, tables')


def scientific(x):
    with localcontext() as ctx:
        ctx.prec = 9
        return format(Decimal(x.numerator) / Decimal(x.denominator), '.7E')


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument('capacity', nargs='*', type=int, help='letter budgets in root-to-leaf order')
    p.add_argument('--L', type=Fraction, default=Fraction(4), help='rational mass ratio, 3 < L <= 5')
    p.add_argument('--verify', action='store_true', help='compare formulas, exclusions and witnesses')
    args = p.parse_args()
    if args.verify:
        verify()
        if not args.capacity:
            return
    cap = tuple(args.capacity)
    if not cap or min(cap) < 1 or not 3 < args.L <= 5:
        p.error('provide positive integer budgets and a mass ratio 3 < L <= 5')
    if not feasible(cap):
        print('不能严格改善。给定这些预算时未满足的必要条件为')
        for j, (x, y) in enumerate(zip(cap, requirements(cap)), 1):
            if x < y:
                print(f'第 {j} 跳至少需要 {y} 个字，当前为 {x} 个。')
        return
    row, policy = controller(cap, args.L)
    print(f'可以严格改善。选用 {row}，各轴最长路点数为 {policy.heights}。')
    print(f'静默下确界 S = {policy.S}，下面两项为近似显示。')
    print('充分的每跳时间预算 τ ≈', scientific(policy.tau))
    print('全程保证改善量的下界 3γ/4 ≈', scientific(3*policy.gap/4))


if __name__ == '__main__':
    main()
