"""Exhaust all ordered undirected graphs without isolates, at the two-ray endpoints.
The independent lower test expands paired walks and checks every adjacent edge.
"""
from itertools import combinations, product
from fractions import Fraction as Q
from math import lcm
import sys
from .real import optimum, frontier, target


def witnesses(n, edges, sol):
    # Lists of zero-based vertices including both ends, indexed by unordered pair.
    path = {e: list(e) for e in edges}
    for v in reversed(range(n)):
        early = [i for i in range(v) if (i,v) in path]
        for i,j in combinations(early, 2):
            w = path[i,v][:-1]+path[j,v][::-1]
            if len(w) > len(path.get((i,j),())):
                path[i,j] = w
    assert all((min(i,j),max(i,j)) in edges for w in path.values()
               for i,j in zip(w,w[1:]))
    assert {(i,j):len(w)-1 for (i,j),w in path.items()} == {
        (i,j):d for j,row in enumerate(sol['parents']) for i,d in row.items()}
    for j in range(n):
        s0 = sol['A']/(1+sol['q'])
        s = [s0]
        for i in range(j):
            if (i,j) in path:
                a = sol['s'][i]
                for _ in path[i,j][1:]:
                    a = (a+sol['A']-sol['G'])/sol['q']
                s.append(a)
        assert max(s) == sol['s'][j]
    gaps = {}
    for (i,j), w in path.items():
        a = sol['s'][i]
        for _ in w[1:]+w[-2:0:-1]:
            a = (a+sol['A']-sol['G'])/sol['q']
        gaps[i,j] = sol['G']+sol['s'][i]-a
    assert min(gaps.values()) == gaps[sol['critical']] >= 0
    assert not min(gaps.values()) or sol['G']==2
    assert sol['power'] == max(sol['t'])


def exhaust(n, edges, sol):
    # Common denominator for L=4. T_d is evaluated with integer floor and ceil,
    # inward rounding of boxes. The extremal solution lies on this grid.
    assert sol['q']==Q(1,4)
    unit = lcm(*(x.denominator for x in sol['s']+[sol['G'],sol['A']]))*4**(2*sol['power']+2)
    s = [int(x*unit) for x in sol['s']]
    A,G = (int(sol[key]*unit) for key in ('A','G'))
    incoming = [[i for i in range(j) if (i,j) in edges] for j in range(n)]

    def H(x):
        return max(A-((-x)//4),4*(x+A))

    def walk(y):
        j = len(y)
        if j == n:
            return
        lo, hi = -s[j],s[j]
        for i,d in sol['parents'][j].items():
            l,u = y[i]-G,-y[i]-G
            for _ in range(1,d):
                l,u = H(l)-G,H(u)-G
            lo,hi = max(lo,l),min(hi,-u)
        top = H(lo)
        assert lo < top <= hi
        for i in incoming[j]:
            assert y[i]-G <= lo and top <= y[i]+G
        walk(y+[lo])
        walk(y+[top])
    walk([])


def run(limit):
    print('n,graphs,bit_vectors,max_D,distinct_D_and_d')
    for n in range(2,limit+1):
        possible = list(combinations(range(n),2))
        types = set()
        count = 0
        for flags in product((0,1), repeat=len(possible)):
            e = {p for p,b in zip(possible,flags) if b}
            if len({j for p in e for j in p})!=n:
                continue
            sol = optimum(n,e)
            witnesses(n,e,sol)
            exhaust(n,e,sol)
            if n <= 4:
                for bits in product((0,1),repeat=n):
                    y = []
                    for j,b in enumerate(bits):
                        y.append(target(sol,j,y)[b])
                    assert all(abs(y[a]-y[b]) <= sol['G'] for a,b in e)
            count += 1
            types.add((sol['power'],sol['distance']))
        print(n,count,count*2**n,max(types)[0],len(types),sep=',',flush=True)
    # Incomparable earlier neighbors, even though each original pair is comparable.
    assert frontier(3,[(0,2),(1,2)],[(0,2),(1,2)]) is None


if __name__ == '__main__':
    run(int(sys.argv[1]) if len(sys.argv)>1 else 6)
