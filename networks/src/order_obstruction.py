"""Generate fixed CNF and RUP traces for the small-dimensional channel obstruction."""
from itertools import product,combinations
from pathlib import Path
from math import comb
import gzip
import sys


def variables(p):
    n=1<<(p-1)
    def index(a,b):
        return b*(b-1)//2+a+1
    def ordered(k,a,b):
        if a>b:
            return -ordered(k,b,a)
        return k*comb(n,2)+index(a,b)
    def overlap(a,b):
        assert a<b
        return p*comb(n,2)+index(a,b)
    return ordered,overlap


def clauses(p,cap):
    n=1<<(p-1)
    z,y=variables(p)
    pos=[(1,)+x for x in product((-1,1),repeat=p-1)]
    pts=pos+[tuple(-v for v in x) for x in pos]
    for k in range(p):
        for a,b,c in combinations(range(n),3):
            r=[z(k,a,b),z(k,b,c),z(k,c,a)]
            yield r
            yield [-l for l in r]
    for j in range(1,n):
        yield [z(0,0,j)]
    for a,b in combinations(range(2*n),2):
        if a%n==b%n:
            yield [-y(a,b)]
            continue
        for k in range(p):
            if pts[a][k]!=pts[b][k]:
                v=z(k,a%n,b%n)
                # z(k,i,j) means threshold i is smaller than threshold j.
                yield [-y(a,b),v*pts[a][k]]
    for ids in combinations(range(2*n),cap+1):
        yield [y(i,j) for i,j in combinations(ids,2)]


def generate(p,cap,backend='glucose4'):
    from pysat.solvers import Solver
    with Solver(name=backend,with_proof=True) as s:
        for c in clauses(p,cap):
            s.add_clause(c)
        print('p',p,'cap',cap,'clauses',s.nof_clauses(),flush=True)
        ok=s.solve()
        if ok:
            print('SAT',s.accum_stats(),flush=True)
            return
        proof=s.get_proof()
        if not proof:
            raise ValueError('No trace')
        print('UNSAT trace',len(proof),s.accum_stats(),flush=True)
        out=Path(f'results/obstruction{p}-{cap}.rup.gz')
        out.write_bytes(gzip.compress(('\n'.join(proof)+'\n').encode(),mtime=0))


if __name__=='__main__':
    for p in range(2,5):
        generate(p,p)
