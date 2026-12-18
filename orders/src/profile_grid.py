"""Draw all six-bit profiles, one directed pair per code, using the published example."""
from itertools import permutations
from pathlib import Path
from xml.sax.saxutils import escape


def profiles(orders):
    result = {}
    for i, j in permutations(sorted(orders[0]), 2):
        word = ''.join('1' if row.index(i) > row.index(j) else '0' for row in orders)
        result.setdefault(word, (i, j))
    return result


def draw():
    rows, missing = (Path(__file__).resolve().parents[1] / 'results/example8.log').read_text().splitlines()
    orders = rows.split()
    first = profiles(orders)
    after = profiles([row[:4]+'9'+row[4:] if n in (3, 5) else row+'9'
                      for n, row in enumerate(orders, 1)])
    assert len(first) == 56 and len(after) == 64
    assert set(after) - set(first) == set(missing.split()[3:])
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 536" role="img"'
             ' aria-labelledby="title desc">',
             '<title id="title">Six orders on eight and nine points</title>',
             '<desc id="desc">Columns give the first three bits and rows the last three. '
             'Each cell gives one ordered pair. The eight orange cells require point 9.</desc>',
             '<rect width="860" height="536" rx="10" fill="#f6f8fb"/>']
    def label(x, y, message, fill='#142b40', size=18, weight=500, start='middle'):
        parts.append(f'<text x="{x}" y="{y}" fill="{fill}" font-family="DejaVu Sans, sans-serif" '
                     f'font-size="{size}" font-weight="{weight}" text-anchor="{start}">{escape(message)}</text>')

    label(32, 40, 'Six orders, 64 profiles', size=25, weight=700, start='start')
    for x, color, t in [(415, '#d8e9ec', '56 on eight points'), (641, '#ffce91', '8 new with point 9')]:
        parts.append(f'<rect x="{x}" y="24" width="19" height="19" rx="4" fill="{color}"/>')
        label(x+27, 39, t, size=16, start='start')
    label(448, 78, 'First three bits', size=16, fill='#455b70')
    for i in range(8):
        label(139+93*i, 108, f'{i:03b}', weight=700)
        label(60, 146+46*i, f'{i:03b}', weight=700)
        for j in range(8):
            word = f'{j:03b}{i:03b}'
            new = word not in first
            a, b = after[word] if new else first[word]
            color = '#ffce91' if new else '#d8e9ec'
            x, y = 95+93*j, 119+46*i
            parts.append(f'<rect x="{x}" y="{y}" width="88" height="41" rx="5" fill="{color}"/>')
            label(x+44, y+27, f'({a}, {b})', '#713705' if new else '#114452', weight=700 if new else 500)
    label(32, 514, 'Rows give the last three bits.  In cell (i, j), bit k = 1 if i follows j in order k.',
          size=16, start='start')
    parts.append('</svg>')
    return '\n'.join(parts)


if __name__ == '__main__':
    print(draw())
