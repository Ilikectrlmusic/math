"""Aggregate the paired path experiments, retaining both violation thresholds."""
import csv
import gzip
from pathlib import Path
import sys

def read_rows(name):
    with gzip.open(Path('data', name+'.csv.gz'), 'rt', encoding='utf-8', newline='') as f:
        yield from csv.DictReader(f)

def key(r):
    return r['group'], r['seed'], r['rep']

def main():
    if not __debug__:
        raise SystemExit('Checks require Python without -O.')
    ids = [key(r) for r in read_rows('parameters')]
    assert len(ids) == len(set(ids)) == 2688
    expected = set(ids)
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['source','variant','setting','rows','above_target','above_silence'])
    for name, case, fields in [
        ('replays', 'violates_G', ('mode', 'bits')),
        ('grid', 'violates_target', ('time_exp', 'noise_exp')),
    ]:
        rows = {}
        for row in read_rows(name):
            a, b = (row[c] for c in fields)
            sample = key(row)
            block = rows.setdefault((a, b), {})
            assert sample in expected and sample not in block
            lo, hi = int(row[case]), int(row['violates_S'])
            assert 0 <= hi <= lo <= 1
            assert lo == (float(row['diff_G' if name == 'replays' else 'diff_target']) > 0)
            assert hi == (float(row['diff_S']) > 0)
            block[sample] = (lo, hi)
        assert len(rows) == (12 if name == 'replays' else 6)
        for (a, b), samples in rows.items():
            assert samples.keys() == expected
            out.writerow([name, a, b, len(samples), *map(sum, zip(*samples.values()))])

if __name__ == '__main__':
    main()
