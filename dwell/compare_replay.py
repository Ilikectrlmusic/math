"""Strict same-platform replay comparison, excluding only elapsed times and gzip headers."""
import argparse
import csv
import gzip
import json
from itertools import zip_longest
from pathlib import Path


def equal(reference, replay):
    if reference.name in ('soc.csv', 'soc.jsonl'):
        with reference.open(encoding='utf-8', newline='') as left, replay.open(encoding='utf-8', newline='') as right:
            def read(handle):
                records = csv.DictReader(handle) if reference.suffix == '.csv' else map(json.loads, handle)
                for row in records:
                    del row['solver_seconds']
                    yield row
            return all(x == y for x, y in zip_longest(read(left), read(right)))
    opener = gzip.open if reference.suffix == '.gz' else open
    with opener(reference, 'rb') as left, opener(replay, 'rb') as right:
        while True:
            block = left.read(1 << 20)
            if block != right.read(1 << 20):
                return False
            if not block:
                return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, help='Run directory printed by restore_check.sh --replay')
    run = parser.parse_args().directory.resolve()
    ref = Path(__file__).resolve().parent
    if run == ref:
        parser.error('Choose a separate replay, not the reference directory.')
    differences = []
    for group in ('data', 'results'):
        files = sorted(x for x in (ref / group).iterdir() if x.is_file() and not x.name.startswith('.'))
        for file in files:
            copy = run / group / file.name
            if not copy.is_file() or not equal(file, copy):
                differences.append(str(file.relative_to(ref)))
        print(f'Compared {len(files)} reference files under {group}/')
    if differences:
        raise SystemExit('Missing or different records: ' + ', '.join(differences))
    print('All reference records match (gzip headers and solver_seconds excluded).')


if __name__ == '__main__':
    main()
