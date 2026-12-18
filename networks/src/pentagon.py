"""Can cross products of two independent pentagon channels carry five extra comparisons?"""
from itertools import combinations
from pathlib import Path
from pysat.solvers import Solver
from pysat.formula import IDPool
import json


def neighborhoods():
    return [[i+g,(i+1)%5+g] for g in (0,5) for i in range(5)]+[[10],[11]]


def solve(height=None):
    p=5
    v=IDPool()
    N=neighborhoods()
    n=len(N)
    with Solver(name='cadical195') as s:
        def x(k,i,j):
            assert i!=j
            if i>j:
                return -x(k,j,i)
            return v.id(('cmp',k,i,j))
        def y(k,i):
            return v.id(('y',k,i))
        def either(a,b,c):
            s.add_clause([a,b,-c])
            s.add_clause([-a,-b,-c])
            s.add_clause([-a,b,c])
            s.add_clause([a,-b,c])
        def ge(k,i,d):
            return v.id(('level',k,i,d))
        if height:
            for k in range(p):
                for i in range(n):
                    s.add_clause([ge(k,i,0)])
                    s.add_clause([-ge(k,i,height)])
                    for h in range(1,height):
                        s.add_clause([-ge(k,i,h),ge(k,i,h-1)])
        def assign(h,i,j,cond=[]):
            for k in range(p):
                r=y(k,h)
                for a in N[i]:
                    for b in N[j]:
                        t=x(k,a,b)
                        s.add_clause([-r,t]+cond)
                        s.add_clause([r,-t]+cond)
                        if height:
                            for d in range(height):
                                s.add_clause([-r,-ge(k,b,d),ge(k,a,d+1)]+cond)
                                s.add_clause([r,-ge(k,a,d),ge(k,b,d+1)]+cond)
        for k in range(p):
            for i,j,l in combinations(range(n),3):
                a,b,c=x(k,i,j),x(k,j,l),x(k,l,i)
                s.add_clause([a,b,c])
                s.add_clause([-a,-b,-c])
            s.add_clause([y(k,0)])
        # Cross pairs and fixed internal pair.
        groups=[]
        for h in range(5):
            assign(h,h,5+(2*h)%5)
        assign(5,0,2)
        assign(7,10,11)
        for idx,(h,o,e) in enumerate([(6,5,None),(8,0,10),(10,5,10),(12,0,11),(14,5,11)]):
            opts=[]
            for j in range(5):
                t=v.id(('select',idx,j))
                opts.append(t)
                a,b=j+o,(j+2)%5+o
                if e is None:
                    assign(h,a,b,[-t])
                else:
                    assign(h,e,a,[-t])
                    assign(h+1,e,b,[-t])
            groups.append(opts)
            s.add_clause(opts)
            for i,j in combinations(opts,2):
                s.add_clause([-i,-j])
        for i,j in combinations(range(16),2):
            u=[]
            for k in range(p):
                t=v.id(('xor',i,j,k))
                either(y(k,i),y(k,j),t)
                u.append(t)
            s.add_clause(u)
            s.add_clause([-a for a in u])
        # Select a canonical axis order by the first few comparisons.
        for k in range(p-1):
            cond=[]
            for i in range(1,7):
                a,b=y(k,i),y(k+1,i)
                s.add_clause([-a,b]+cond)
                c=v.id(('lex',k,i))
                either(a,b,c)
                cond.append(c)
        if not s.solve():
            print('UNSAT',s.accum_stats(),flush=True)
            return
        m=set(s.get_model())
        rows=[[sum(x(k,i,j) in m for j in range(n) if i!=j) for i in range(n)] for k in range(p)]
        if height:
            rows=[[sum(ge(k,i,d) in m for d in range(1,height)) for i in range(n)] for k in range(p)]
        print('SAT',s.accum_stats(),flush=True)
        print(rows,flush=True)
        return rows


if __name__=='__main__':
    import sys
    h=int(sys.argv[1]) if len(sys.argv)>1 else None
    out=solve(h)
    if out:
        Path('results/pentagon'+(str(h) if h else '')+'.json').write_text(json.dumps(out)+'\n')
