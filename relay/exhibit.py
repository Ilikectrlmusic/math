"""Regenerate the cover diagram and verify the data shown by the offline viewer."""
import json
from pathlib import Path
import re
from region import FRONT, INDIVIDUAL, feasible

ROOT = Path(__file__).resolve().parent


def draw():
    html = (ROOT / 'budgets.html').read_text(encoding='utf-8')
    source = re.search(r'<script type="application/json" id="allocations">(.*?)</script>', html, re.S)
    if not source or json.loads(source[1]) != [list(row) for row in FRONT]:
        raise ValueError('Interactive table does not match region.FRONT')
    first, second = FRONT[0], FRONT[1]
    if feasible(INDIVIDUAL) or not all(map(feasible, FRONT)):
        raise ValueError('Unexpected capacity classification')
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 248" role="img" aria-labelledby="t d">',
           '<title id="t">Five links, two feasible allocations</title>',
           '<desc id="d">Individual minima cannot be attained together. '
           'The second and third links can carry larger alphabets to retain seven symbols at link five.</desc>',
           '<rect width="920" height="248" fill="#f2f6f7" rx="11"/>']
    def text(x, y, value, size=17, weight=500, fill='#1a3545', anchor='middle'):
        svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="DejaVu Sans, sans-serif" '
                   f'font-size="{size}" font-weight="{weight}" fill="{fill}">{value}</text>')

    text(27, 35, 'Alphabet size', 17, 700, anchor='start')
    text(801, 35, 'Joint test', 17, 700)
    for n in range(5):
        text(257+n*92, 35, 'Link ' + str(n+1), 16, 600)
    svg.append('<path d="M27 49H893" stroke="#b9cbd0"/>')
    for j, (row, name) in enumerate([(INDIVIDUAL, 'Separate minima'), (first, 'Smallest total'),
                                     (second, 'Keep link 5 at 7')]):
        y = 84+60*j
        text(27, y+6, name, 17, 500, anchor='start')
        svg.append(f'<path d="M257 {y}H625" stroke="#8fa7ae" stroke-width="2"/>')
        for i, (size, low) in enumerate(zip(row, INDIVIDUAL)):
            changed = size > low
            color = '#00695f' if changed else '#d9e6ea'
            x = 257+i*92
            svg.append(f'<rect x="{x-30}" y="{y-21}" width="60" height="42" rx="7" fill="{color}"/>')
            text(x, y+7, size, 21, 700, 'white' if changed else '#183847')
        yes = feasible(row)
        text(801, y+6, 'Feasible' if yes else 'Infeasible', 18, 700, '#00695f' if yes else '#a33818')
    return '\n'.join(svg + ['</svg>'])


if __name__ == '__main__':
    print(draw())
