"""Generate the main table using the held-out and exploratory groups; standard library only."""
import csv
import statistics
from math import isclose
from pathlib import Path

root = Path(__file__).resolve().parents[1] / 'results'
designs = [
    ('triangle', '三方向单组'), ('short', '四方向首级'),
    ('long', '直接用末级'), ('staged', '逐级重估'),
    ('fixed', '固定 70 ns 合并'), ('fixed2', '固定 140 ns 合并'),
    ('equal_time', '同总时长均分'), ('geometric', '逐级加权合并'),
    ('simplex', '三方向逐级'),
]


def read(name):
    with (root / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def main():
    summary = {r['scheme']: r for r in read('summary') if float(r['nu']) == 1e-9}
    data = {g: read(g) for g in ('holdout', 'budget')}
    print(r'\newcommand{\HoldoutRows}{%')
    for i, (scheme, title) in enumerate(designs):
        if i == 4:
            print(r'\midrule')
        s = summary[scheme]
        group = 'holdout' if i < 4 else 'budget'
        rows = [r for r in data[group] if r['scheme'] == scheme and float(r['noise']) == 1e-9]
        assert s['origin'] == group and sorted(int(r['seed']) for r in rows) == list(range(814000, 814064))
        passed = 0
        for r in rows:
            feasible = max(float(r[key]) for key in ('vel', 'pos', 'vtask', 'qtask')) <= 1
            assert feasible == (r['sample_feasible'] == 'True')
            passed += feasible
        assert passed == int(s['passed'])
        def mean(k):
            return statistics.mean(float(r[k]) for r in rows)
        med = statistics.median(float(r['ident_error']) for r in rows)
        assert isclose(med, float(s['ident_error_med']), rel_tol=1e-11)
        assert isclose(mean('packets'), float(s['packets_mean']), rel_tol=1e-11)
        fields = [title, f"{mean('pilot_count'):.0f}", f"{1e6*mean('pilot_duration'):.2f}",
                  str(passed), f'{med:.4g}', f"{mean('packets'):,.0f}"]
        print(' & '.join(fields) + r' \\')
    print('}')

    scaling = read('scaling')
    assert len(scaling) == 216
    print(r'\newcommand{\ScaleRows}{%')
    for power in range(4, 10):
        row = [f'$10^{{-{power}}}$']
        for fraction in (1e-3, 1e-2, 3e-2):
            group = [z for z in scaling if float(z['noise_fraction']) == fraction
                     and float(z['eps']) == 10.0 ** -power]
            assert len(group) == 12 and all(z['pilot_ok'] == 'True' for z in group)
            counts = {int(z['pilot_count']) for z in group}
            assert len(counts) == 1
            row.append(f"{counts.pop()} / {max(float(z['norm_error']) for z in group):.2f}")
        print(' & '.join(row) + r' \\')
    print('}')


if __name__ == '__main__':
    main()
