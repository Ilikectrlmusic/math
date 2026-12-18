"""Compare a regenerated results/ directory with distributed tables and optional raw data."""
import argparse
from collections import Counter
import csv
import gzip
from itertools import zip_longest
from pathlib import Path
from zipfile import ZipFile
from datasets import ROOT, STUDIES, file_table, verify

TIMING = {'elapsed', 'elapsed_batch', 'elapsed_main'}


def opened(path, mode):
    opener = gzip.open if path.suffix == '.gz' else open
    options = {} if mode == 'rb' else {'encoding': 'utf-8-sig', 'newline': ''}
    return opener(path, mode, **options)


def equal_streams(a, b):
    while True:
        chunk = a.read(1 << 20)
        if chunk != b.read(1 << 20):
            return False
        if not chunk:
            return True


def compare(ref, got):
    with opened(ref, 'rb') as a, opened(got, 'rb') as b:
        if equal_streams(a, b):
            return 'identical content'
    if ref.suffix == '.npz':
        with ZipFile(ref) as a, ZipFile(got) as b:
            if (sorted(a.namelist()) != sorted(b.namelist())
                    or len(set(a.namelist())) != len(a.namelist())):
                raise ValueError('different or duplicate NPZ members')
            for member in a.namelist():
                with a.open(member) as left, b.open(member) as right:
                    if not equal_streams(left, right):
                        raise ValueError(f'array bytes differ in {member}')
        return 'identical NPY members'
    if ref.name.endswith(('.csv', '.csv.gz')):
        with opened(ref, 'rt') as a, opened(got, 'rt') as b:
            left, right = csv.reader(a), csv.reader(b)
            names = next(left, None)
            if not names or names != next(right, None):
                raise ValueError('different or missing CSV header')
            changed = set()
            for row, (x, y) in enumerate(zip_longest(left, right), 2):
                if x is None or y is None or len(x) != len(names) or len(y) != len(names):
                    raise ValueError(f'CSV row count or width differs at row {row}')
                for key, old, new in zip(names, x, y):
                    if old != new:
                        if key not in TIMING:
                            raise ValueError(f'CSV row {row}, field {key}: {old[:50]!r} != {new[:50]!r}')
                        changed.add(key)
        return ('except ' + ', '.join(sorted(changed))) if changed else 'identical CSV fields'
    raise ValueError('file contents differ')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=STUDIES)
    parser.add_argument('results', type=Path, help='The regenerated results/ for this stage')
    parser.add_argument('--data', type=Path, help='Verified reference root containing motion/')
    args = parser.parse_args()
    sub = Path('motion') / ('' if args.stage == 'base' else args.stage)
    base = ROOT / sub
    records = {}
    for row in (base / 'MANIFEST.sha256').read_text(encoding='utf-8').splitlines():
        sha, path = row.split(maxsplit=1)
        if path.startswith('results/'):
            records[Path(path).relative_to('results')] = (base / path, sha)
    if not records:
        parser.error('No distributed references found')
    verify(base / 'results', {str(k): (None, v[1]) for k, v in records.items()})
    print(f'{len(records)} repository references verified')
    if args.data:
        entries = file_table()[args.stage]
        verify(args.data, entries)
        for path, (_, sha) in entries.items():
            relative = Path(path).relative_to(sub / 'results')
            if relative in records:
                parser.error(f'Overlapping references: {relative}')
            records[relative] = (args.data / path, sha)
        print(f'{len(entries)} Release references verified')
    summary = Counter()
    failures = 0
    for name, (ref, _) in sorted(records.items()):
        got = args.results / name
        try:
            if ref.samefile(got):
                raise ValueError('reference and candidate are the same file')
            summary[compare(ref, got)] += 1
        except (OSError, ValueError, csv.Error) as exc:
            print(f'FAIL {name}: {exc}')
            failures += 1
    print(f'{args.stage}: {dict(summary)}, {failures} failed')
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
