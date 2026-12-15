"""Rational Bernstein proof of a strict advantage of response-dependent return timing.
No fitted data or floating comparisons enter the proof. See notes/interval.md.
"""
import json
from math import comb,lcm
from fractions import Fraction as F
from pathlib import Path
from itertools import product
from sympy.polys.rings import ring
from sympy import QQ
import numpy as np

R,X,Y,G,H=ring('X,Y,G,H',QQ)
f=lambda n,d=1:QQ(n,d)

def coeffs(P):
    # Clear all power coefficient denominators, then change basis one axis at a time.
    deg=tuple(max(k[i] for k in P) for i in range(4))
    if deg[0]>0:deg=(max(48,deg[0]),*deg[1:])
    den=lcm(*(int(c.denominator) for c in P.values()))
    z=np.zeros([n+1 for n in deg],dtype=object)
    for k,c in P.items():z[k]=int(c*den)
    for j,n in enumerate(deg):
        scale=lcm(*(comb(n,k) for k in range(n+1)))
        W=np.array([[comb(i,k)*(scale//comb(n,k)) for k in range(n+1)] for i in range(n+1)],dtype=object)
        v=np.tensordot(W,z,axes=(1,j));z=np.moveaxis(v,0,j)
        den*=scale
    return z,den


def certify(P,name,strict,report):
    w,den=coeffs(P)
    lo=w.min()
    item=dict(shape=list(w.shape),nonzero=int(np.count_nonzero(w)),count=w.size,min=str(F(lo,den)))
    report[name]=item
    print(name,item if lo>=0 else ('failed',np.unravel_index(w.argmin(),w.shape),float(F(lo,den))))
    return lo>0 if strict else lo>=0


def pair(a,b,t,i,j):
    # Observation F=0, blind B=1, wait W=2. Entries scaled by b.
    U=[(t,b),(R.one,1-t+t*b),(2*t,R.one)]
    x,c=U[i];y,d=U[j]
    return (b*((1+a)*(1+x)*y-(1-a)*(1+y)*x),
            (1+a)*c*y+(1-a)*d*x)


def main():
    report={}
    D=f(79,100)+G*f(1,100)
    t=f(64,100)+H*f(2,100)
    a=f(1,2)+(D-f(1,2))*X
    b=a+(D-a)*Y
    n,d=pair(D,D,t,2,1)
    ok=certify(n-d,'corner_gt_1',True,report)
    for i,j in [(1,1),(2,2),(1,2)]:
        r,s=pair(D,D,t,i,j)
        # (1 + 1/C_mixed)/(1+1/C_ij) > 101/100
        ok &= certify(100*(n+d)*r-101*n*(r+s),'gap_%d%d'%(i,j),True,report)
    ok &= certify(100*(n+d)*2*D-101*n*(2*D+1),'gap_sim',True,report)
    for rev in (False,True):
        x,y=(b,a) if rev else (a,b)
        sn=(1+D)*x*(1-y)+(1-D)*y*(1+x)
        sd=D*(1+x)*(1-y)
        for i,j in product([0,2],[0,1]):
            r,s=pair(a,b,t,i,j)
            # Cij*(1-lambda(A+B)) <= 1, lambda=(n-d)/(2n)
            poly=2*n*sd*(s-r)+(n-d)*sn*r
            ok &= certify(poly,'ordered_%d_%d%d'%(rev,i,j),False,report)
    assert ok
    t0=f(13,20);D0=f(4,5)
    num,den=pair(D0,D0,t0,2,1)
    N,K=F(int(num[(0,)*4].numerator),int(num[(0,)*4].denominator)),F(int(den[(0,)*4].numerator),int(den[(0,)*4].denominator))
    C=N/K
    assert C==F(14480,10131)
    ans=dict(L='9',t='13/20',C=str(C),ratio=str((1+1/C)/4),bounds=report)
    print('total',sum(z['count'] for z in report.values()),'H',ans['ratio'])
    Path('results/certificate.json').write_text(json.dumps(ans,indent=2)+'\n')


if __name__=='__main__':main()
