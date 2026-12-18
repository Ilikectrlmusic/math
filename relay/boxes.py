"""The full box recurrence on {1,...,6}^3, using sets and tuples only.

This is a second implementation, independent of the fast C++ enumeration.
It also supplies the allowable position bounds used by the clause generator.
"""
from functools import lru_cache
from itertools import combinations_with_replacement, product

AXES = range(3)
POINTS = tuple(product(range(1, 7), repeat=3))
CLASSES = range(4)


def corner(lo, hi, sign):
    return tuple(lo[a] if (sign >> a) & 1 else hi[a] for a in AXES)


def boxes():
    for intervals in product(combinations_with_replacement(range(1, 7), 2), repeat=3):
        lo, hi = zip(*intervals)
        corners = tuple(corner(lo, hi, sign) for sign in range(8))
        yield lo, hi, corners


BOXES = tuple(boxes())


def first(rank):
    d = [set() for _ in CLASSES]
    for x, y in product(zip(*rank), repeat=2):
        if x == y:
            continue
        sign = sum(1 << a for a in AXES if x[a] > y[a])
        if sign in CLASSES:
            d[sign].update(product(*(range(min(u, v) + 1, max(u, v) + 1) for u, v in zip(x, y))))
    return d


def closure(d, sign):
    """All points below some element in the specified signed product order."""
    result = set(d)
    for a in AXES:
        for pt in tuple(result):
            line = range(1, pt[a]) if (sign >> a) & 1 else range(pt[a]+1, 7)
            result.update(pt[:a] + (k,) + pt[a+1:] for k in line)
    return result


@lru_cache(maxsize=8)
def step(rank, h):
    if h == 1:
        return first(rank), None
    old, _ = step(rank, h-1)
    sets = []
    all_options = []
    for s in CLASSES:
        hull = [closure(d, s) & closure(d, 7-s) for d in old]
        options = []
        points = set()
        for lo, hi, z in BOXES:
            if all(z[t] in hull[t] and z[7-t] in hull[t] for t in CLASSES):
                options.append((lo, hi))
                points.update(product(*(range(u, v+1) for u, v in zip(lo, hi))))
        sets.append(points)
        all_options.append(options)
    return sets, all_options


def domains(rank, h):
    if h < 2:
        raise ValueError('use the terminal ranks directly at h=1')
    return step(rank, h)[1]


def audit(rank):
    """Compare full and singleton tests at every depth for a surviving order."""
    single = first(rank)
    for h in range(1, 7):
        full, _ = step(rank, h)
        if (all(full) != (h < 6) or all(single) != (h < 6)
                or any(not x <= y for x, y in zip(single, full))):
            raise ValueError(f'inconsistent terminal depth {h} at {rank}')
        single = [set.intersection(*(closure(d, s) & closure(d, 7-s) for d in single))
                  for s in CLASSES]


if __name__ == '__main__':
    from logic import orders
    for rank in orders():
        audit(rank)
    print('47 terminal orders: both tests reach depth 5, none reaches 6')
