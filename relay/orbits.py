"""Expand each seven-letter representative independently and compare raw survivors."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import permutations, product
from pathlib import Path
from logic import HERE


def rows(path):
    for line in path.read_text(encoding='ascii').splitlines():
        a, b, c, h, k, count = line.split()
        if a != '0123456' or any(sorted(w) != list(a) for w in (b, c)) or h != k or h != '5':
            raise ValueError(line)
        yield (a, b, c), int(count)


def orbit(key):
    # Regard each letter as a point, without a label. Sort by its new axis 0.
    for axes, flips in product(permutations(range(3)), product((False, True), repeat=3)):
        pts = sorted(tuple(6-int(v[a]) if f else int(v[a]) for a, f in zip(axes, flips))
                     for v in zip(*key))
        yield tuple(''.join(map(str, column)) for column in zip(*pts))


def check(path=None):
    full = set()
    for key, count in rows(HERE / 'results' / 'five.txt'):
        expanded = set(orbit(key))
        if min(expanded) != key or len(expanded) != count or expanded & full:
            raise ValueError(f'invalid or repeated orbit of {key}')
        full.update(expanded)
    if len(full) != 2232:
        raise ValueError(f'wrong total {len(full)}')
    if path:
        raw = list(rows(path))
        if len(raw) != len(full) or {x for x, n in raw if n == 1} != full:
            raise ValueError('unreduced enumeration disagrees with expanded union')
    digest = sha256(''.join(' '.join(x)+'\n' for x in sorted(full)).encode('ascii')).hexdigest()
    print(f'{len(full)} distinct terminal triples, SHA-256 {digest}')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('raw', nargs='?', type=Path, help='stderr from cuts --raw-list')
    check(parser.parse_args().raw)
