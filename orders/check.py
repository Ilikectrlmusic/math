"""Standalone verification of the eight-object example and archived ranks."""
from itertools import permutations, product
import json
from pathlib import Path
from src.optimal import optimal

if not __debug__:
    raise RuntimeError("Enable assertions")
root = Path(__file__).resolve().parent
orders = (root/'results/example8.log').read_text().splitlines()[0].split()
assert len(orders)==6
assert all(sorted(order)==list('12345678') for order in orders)

def words(rows):
    return {tuple(int(row.index(x)>row.index(y)) for row in rows)
            for x,y in permutations(rows[0],2)}

assert len(words(orders))==56
extended = [row[:4]+'9'+row[4:] if i in (3,5) else row+'9'
            for i,row in enumerate(orders,1)]
assert words(extended)==set(product((0,1), repeat=6))
print('Six orders: 56 different profiles on 8 points, all 64 on 9 points.')
for p in range(1,14):
    rank=optimal(p)
    m=len(rank[0])
    assert len(rank)==p and all(sorted(r)==list(range(m)) for r in rank)
    assert (m-2)*(m-1)<2**p<=m*(m-1)
    pairs=set()
    for count in range(1,m+1):
        j=count-1
        for i in range(j):
            b=tuple(int(r[i]>r[j]) for r in rank)
            pairs.update([b,tuple(1-x for x in b)])
        assert len(pairs)==min(count*(count-1),2**p)
for file in sorted((root/'results').glob('ranks*.json')):
    p=int(file.stem[5:])
    assert optimal(p)==json.loads(file.read_text())
print('All prefixes through dimension 13 and all stored rank tables agree.')
