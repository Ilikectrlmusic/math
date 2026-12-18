"""Rational supporting planes for the chain program. Run from networks."""
import itertools
import json
import sys
from fractions import Fraction as Q
from pathlib import Path

from .order import protocol, horizon
sys.path.append(str(Path(__file__).resolve().parents[2]))
from dwell.src.exact import Constants, line, maxima
from dwell.src.simplex import solve
import math


def network(kind, n):
    e = set(itertools.pairwise(range(n)))
    if kind == 'ring':
        e.add((0, n-1))
    elif kind == 'complete':
        e.update(itertools.combinations(range(n), 2))
    elif kind == 'square':
        e.update((i, i+2) for i in range(n-2))
    elif kind != 'path':
        raise ValueError(kind)
    return sorted(e)


def certificate(kind, n, L, common, tol=Q(1,10**7)):
    c = Constants.make(L)
    q, r, Z, S = c.q, c.r, c.Z, c.S
    edges = network(kind, n)
    word = [i for i, _ in protocol(horizon(n, edges))['word']]
    m = len(word)
    beta = [1+(0 if common else i) for i in range(n)]
    start = max(beta)+1
    rows, keys, seen = [], [], set()

    def add(key, terms, rhs):
        if key not in seen:
            seen.add(key)
            keys.append(key)
            rows.append((terms, rhs))

    def var(j, a):
        v = start + 2*(j % m)
        return [(v, a), (v+1, -a)]

    def cut(j, branch, p):
        a, b, h = line(q, branch, p)
        k = 1+int(j == m-1)
        add(('cut',j,branch,str(p)),
            [(0,k), (beta[word[j]],-h)]+var(j,a)+var(j+1,-1),
            k*S+(1-a)*c.ym-b-h*Z)

    for i in range(1 if common else n):
        add(('bound',i), [(beta[i],1)], Z)
    for i, j in edges:
        for a, b in ((i,j),(j,i)):
            add(('pilot',a,b), [(0,1),(beta[a],-2/(1-q)),(beta[b],2*q/(1-q))], Q(0))
    for j in range(m):
        cut(j,'A',q)
        cut(j,'B',1/r)
    trace = []
    digits = 10
    for _ in range(70):
        x, dual, pivots = solve(rows, start+2*m)
        old_count = len(rows)
        digits = max(digits, math.ceil(-math.log10(x[0]*tol)/2)+3)
        z = [Z-x[b] for b in beta]
        low = [c.ym+x[v]-x[v+1] for v in range(start,start+2*m,2)]
        delta = Q(0)
        for j, i in enumerate(word):
            k = 1+int(j == m-1)
            for height, branch, p in maxima(q,z[i],low[j]):
                error = (height-low[(j+1)%m])/k-(S-x[0])
                if error > 0:
                    delta = max(delta,error)
                    a, b = (q,Q(1)) if branch=='A' else (Q(1),1/q)
                    cut(j,branch,min(b,max(a,round(p,digits))))
        trace.append([pivots,str(x[0]),str(delta)])
        if delta <= tol*x[0]:
            break
        # Repair only the scalar orbit. Rounding upward preserves inequalities.
        g = x[0]*(1-tol)
        GG = S-g
        scale = 10**(m*len(str(L))+2*digits+8)
        repaired = [low[0]]
        for i in word[:-1]:
            y = max(maxima(q,z[i],repaired[-1]))[0]-GG
            repaired.append(Q(math.ceil(scale*y),scale))
        if max(maxima(q,z[word[-1]],repaired[-1]))[0] <= low[0]+2*GG:
            low = repaired
            delta = x[0]-g
            break
        # Retain the supporting basis, all initial planes and all fresh cuts.
        if len(rows) > 5*m+3*n:
            keep = [a for a,key in enumerate(keys)
                    if a in dual or a >= old_count or key[0]!='cut'
                    or Q(key[-1]) in (q,1/r)]
            rows = [rows[a] for a in keep]
            keys = [keys[a] for a in keep]
            seen = set(keys)
    else:
        raise RuntimeError('insufficient precision')
    assert x[0] > delta
    return dict(kind=kind, n=n, L=L, common=common, edges=edges, word=word,
                z=list(map(str,z)), low=list(map(str,low)), lower=str(x[0]-delta),
                upper=str(x[0]), dual=[[keys[j],str(y)] for j,y in sorted(dual.items())],
                trace=trace)


def cases():
    for n, L in itertools.product((3,4,5,6,8,10), (4,5,10,17,65)):
        yield 'ring', n, L
    for n, L in itertools.product((4,5), (4,17,65)):
        yield 'complete', n, L
    for n, L in itertools.product((5,), (4,17,65)):
        yield 'path', n, L
        yield 'square', n, L


if __name__ == '__main__':
    with open('results/chain.jsonl','w') as f:
        for case in cases():
            for common in (False, True):
                cert = certificate(*case, common)
                f.write(json.dumps(cert,separators=(',',':'))+'\n')
                f.flush()
                print(*case, common, len(cert['trace']), float(Q(cert['lower'])), flush=True)
