"""The five-link tests and their allowed first-link experiments."""
from logic import generate, orders
from skip import skip

REP = (0, 1, 3, 4, 6, 9, 10, 17, 18, 20, 22, 43, 46)
FOUR = (0, 1, 30, 32)
EXTRA = (27, 28, 31, 33)
PARTIAL = (0, 1, 2, 3)


def instance(tag, number):
    rank = orders()[number]
    if tag == 'xx7x':
        # Select one root observation. Every actual protocol must handle it.
        t = 2 if number in (2, 15, 16, 38) else 0
        return skip(rank, (1, 2), 7, (t,))
    if tag == 'x68x':
        return generate(rank, (1, 8, 6, 8), levels=(0, 1, 2), fixed_masks=PARTIAL)
    if tag == '478x':
        return generate(rank, (1, 4, 7, 8), levels=(0, 1, 2))
    if tag == '469x':
        return generate(rank, (1, 4, 6, 9), levels=(0, 1, 2))
    if tag == '46xx':
        return generate(rank, (1, 4, 6), levels=(0, 1, 2))
    if tag == 'x6x7':
        return skip(rank, (1, 8, 6), 7, PARTIAL)
    if tag == '46x8':
        return skip(rank, (1, 4, 6), 8)
    raise KeyError(tag)


def cases():
    """A lifted case discharges all smaller sign classes in cover()."""
    for i in REP:
        yield ('469x' if i in FOUR else '46xx'), i
        yield '478x', i
        yield 'x68x', i
    for i in EXTRA:
        yield '46xx', i
    for i in FOUR:
        yield '46x8', i
    for i in range(47):
        yield 'xx7x', i
        yield 'x6x7', i


def transform(layer, perm, flip):
    for t, boxes in enumerate(layer):
        w = flip ^ sum(((t >> a) & 1) << j for j, a in enumerate(perm))
        for lo, hi in boxes:
            left = tuple(7-hi[a] if (flip >> j) & 1 else lo[a] for j, a in enumerate(perm))
            right = tuple(7-lo[a] if (flip >> j) & 1 else hi[a] for j, a in enumerate(perm))
            yield min(w, 7-w), left, right


def cover():
    """Check actual box containment for all three levels in each quotient case.

    Prefix tests with tag ending in x and not starting with xx use the terminal
    orders only via these sets.  We check their inclusion before restricting
    the root masks or naming letters in order of use.
    """
    from boxes import domains
    from itertools import permutations, product
    data = [[domains(rank, h) for h in (3, 4, 5)] for rank in orders()]
    identity = (0, 1, 2)
    targets = {j: [set(transform(d, identity, 0)) for d in data[j]] for j in REP}
    used = set()
    for i, three_layers in enumerate(data):
        for j, perm, flip in product(REP, permutations(identity), range(8)):
            if i in REP and j != i:
                continue
            if all(all(item in allowed for item in transform(layer, perm, flip))
                   for layer, allowed in zip(three_layers, targets[j])):
                if j in FOUR:
                    used.add(i)
                yield i, j, ''.join(map(str, perm)), flip
                break
        else:
            raise ValueError(f'uncovered terminal order {i}')
    if used != set(FOUR + EXTRA):
        raise ValueError('recheck the separate layer-4 tests')


if __name__ == '__main__':
    print('index,representative,permutation,flip')
    for row in cover():
        print(*row, sep=',')
