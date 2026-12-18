"""Check stored *feasible values* for finite experiments, without a solver.

Also test the outward rounding map on genuine continuously parameterized local
observations. Small rational fixtures include zero pilot, both pilot signs,
endpoint observations and a shared gain in several dimensions.
"""
from collections import defaultdict
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import json
import random


def lattice(L,N):
    q = Q(1,L)
    x = [q]
    while x[-1] < 1:
        x.append(min(x[-1]+x[-1]/N,Q(1)))
    return x


def observations(u,K,N):
    for A in K:
        for B in K:
            if B < A:
                continue
            ends = [(abs(d)*(B-A)/2-1, d*(B+A)/2) for d in u]
            for indices in product(range(N+1),repeat=len(u)):
                alpha = tuple(c+r*(1-2*Q(j,N)) for j,(r,c) in zip(indices,ends))
                yield alpha,[k for k in K if A<=k<=B]


def check(data):
    name,L,N,p,n,edges,arcs = data['instance']
    G = Q(data['G'])
    us = [list(map(Q,row)) for row in data['u']]
    K = lattice(L,N)
    assert len(us)==n and all(len(row)==p for row in us)
    for i,j in edges:
        for a,b in zip(us[i],us[j]):
            assert 2+max(abs(a*k-b*l) for k in K for l in K)<=G
    D = {(i,tuple(s),index):tuple(map(Q,row)) for i,s,index,row in data['D']}
    B = defaultdict(dict)
    for i,s,x,l,h in data['boxes']:
        boxes = B[i,tuple(s)]
        assert tuple(x) not in boxes and len(l)==len(h)==p
        boxes[tuple(x)] = list(zip(map(Q,l),map(Q,h)))
        assert all(-16<=a<=b<=16 for a,b in boxes[tuple(x)])
    # Traverse forwards using every active tuple and all deliveries.
    count = 0
    seen = set()
    checks = 0
    incoming = [[k for k,e in enumerate(arcs) if e[1]==i] for i in range(n)]
    outgoing = [[k for k,e in enumerate(arcs) if e[0]==i] for i in range(n)]
    def visit(i,state,boxes):
        nonlocal count,checks
        if i==n:
            for a,b in edges:
                for (l,h),(u,v) in zip(boxes[a],boxes[b]):
                    assert max(h-u,v-l) <= G
            count += 1
            return
        s = tuple(state[k] for k in incoming[i])
        assert B[i,s]
        if (i,s) not in seen:
            seen.add((i,s))
            for ix,(alpha,ks) in enumerate(observations(us[i],K,N)):
                d = D[i,s,ix]
                assert len(d)==p and max(map(abs,d)) <= 22*L
                assert max(map(abs,d))*ks[-1] <= 22
                for k in ks:
                    assert all(abs(k*u-a)<=1 for u,a in zip(us[i],alpha))
                    y = [2*a+k*t for a,t in zip(alpha,d)]
                    assert any(all(a<=v<=b for (a,b),v in zip(box,y))
                               for box in B[i,s].values())
                    checks += 1
        for x,box in B[i,s].items():
            assert len(x)==len(outgoing[i])
            assert all(0<=t<len(arcs[e][2]) for t,e in zip(x,outgoing[i]))
            for delivered in product(*(arcs[e][2][t] for t,e in zip(x,outgoing[i]))):
                visit(i+1,{**state,**dict(zip(outgoing[i],delivered))},boxes+[box])
    visit(0,{},[])
    assert count
    return [name,len(K),len(seen),count,checks,str(G)]


def rounding():
    rng = random.Random(20261216)
    count = 0
    for L,N,p in product([4,10,65,401],[1,2,5,13,61],[1,2,7,16]):
        q=Q(1,L)
        K=lattice(L,N)
        for case in range(64):
            u=[rng.choice([Q(0),Q(199,100),Q(-199,100),Q(rng.randint(-99,99),50)]) for a in range(p)]
            # Avoid a pilot outside the model range only at the endpoints |u|=2.
            k=rng.choice([q,Q(1),q+(1-q)*Q(rng.randrange(1001),1000)])
            alpha=[k*d-rng.choice([Q(1),Q(-1),Q(rng.randrange(-100,101),100)]) for d in u]
            a,b=q,Q(1)
            for d,h in zip(u,alpha):
                if d:
                    r,t=sorted(((h-1)/d,(h+1)/d))
                    a=max(a,r)
                    b=min(b,t)
            assert a<=k<=b
            A=max(x for x in K if x<=a)
            B=min(x for x in K if x>=b)
            khat=min((x for x in K if A<=x<=B),key=lambda x:abs(k-x))
            assert abs(k-khat)*2*N<=B
            for d,h in zip(u,alpha):
                l=max(d*A,d*B)-1
                r=min(d*A,d*B)+1
                j=max(0,min(N,round((h-l)*N/(r-l))))
                fitted=l+(r-l)*Q(j,N)
                assert abs(fitted-h)*N<=3
                assert abs(fitted-d*A)<=1 and abs(fitted-d*B)<=1
                for D in [22/B,-22/B]:
                    assert N*abs(2*h+k*D-2*fitted-khat*D)<=17
            count += 1
    return count


if __name__ == '__main__':
    assert __debug__
    print('instance,grid_size,reachable_states,transcripts,local_experiments,feasible_G')
    cases = sorted(Path('results/grid').glob('*.json'))
    assert len(cases) == 12, "incomplete finite-grid fixture set"
    for path in cases:
        print(*check(json.loads(path.read_text())),sep=',',flush=True)
    print('rounding',rounding(),sep=',')
