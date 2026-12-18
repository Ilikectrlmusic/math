"""Generate LaTeX points and paired-sample rows from the distributed CSVs."""
import csv
import math
from pathlib import Path

data = Path(__file__).resolve().parents[1] / 'results'


def rows(name):
    with (data / name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def command(name, value):
    print('\\newcommand{\\' + name + '}{%' + '\n' + value + '%\n}')


def main():
    grid = rows('dominance.csv')
    assert len(grid) == 35
    assert sum(int(z['advantage_certified']) for z in grid) == 6
    series = sorted([z for z in grid if z['L'] == '65'], key=lambda z: int(z['d']))
    assert [int(z['d']) for z in series] == list(range(1, 8))
    out = []
    for key, line, mark in [('common_real_ub', 'orange!80!black,dashed', 'square'),
                            ('free_bit_lb', 'teal', 'dot')]:
        pts = [(r['d'], math.log10(float(r[key]))) for r in series]
        out.append(r'\draw[thick,' + line + '] ' +
                   ' -- '.join(f'({d},{y:.7f})' for d, y in pts) + ';')
        for d, y in pts:
            center = f'({d},{y:.7f})'
            if mark == 'dot':
                out.append(r'\fill[teal] ' + center + ' circle (2.15pt);')
            else:
                out.append(r'\draw[orange!80!black,fill=white] ' + center +
                           ' ++(-2pt,-2pt) rectangle ++(4pt,4pt);')
    command('DepthSeries', '\n'.join(out))
    table = []
    for z in rows('pairs.csv'):
        if (z['mode'], z['family'], z['metric']) != ('uniform', 'primary', 'peak'):
            continue
        assert z['trial'] == 'free_bit' and z['base'] == 'silent'
        assert int(z['wins']) + int(z['losses']) == 256
        line = [z['L'], z['d'], {'path': '路径', 'binary': '二叉树', 'comb': '梳形树'}[z['topology']],
                f"{float(z['estimate']):.5f}",
                f"$[{float(z['lo']):.5f}, {float(z['hi']):.5f}]$", z['wins'], z['losses']]
        table.append(' & '.join(line) + r' \\')
    assert len(table) == 5
    command('MeanComparison', '\n'.join(table))


if __name__ == '__main__':
    main()
