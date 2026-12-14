"""Conditional endpoint game with all other gains revealed to each actor.
This is a relaxation, not the physical communication protocol.
Scalars may be fractions.Fraction. Work O(N) for the whole vector.
"""
from math import prod

def coefficient(l,r,m,n):
    """G for group baselines +1 and -1, ratio k_min / k_max in each group."""
    def price(q,u):
        return (1+q)*(1+u)/((1-q)*(1-u))
    return 4/(price(l,r**n)+price(r,l**m))

def solve(l,r,high,low):
    """Return diameter bound, a certificate center, impulses and resulting endpoints."""
    x=(1-l)/(1+l);y=(1-r)/(1+r)
    P=l**len(high);Q=r**len(low)
    G=coefficient(l,r,len(high),len(low))
    C=1-G*(1+Q)/(2*x*(1-Q))
    A=1-G/(2*x)-C
    B=-1+G/(2*y)-C
    H=prod(k/l for k in high);J=prod(k/r for k in low)
    center=C+A*J+B*H
    # H/k and J/k use every other member of the same group. Each quotient
    # equals a leave-one-out product, implemented in linear total time.
    u=[B*(H/k)-2*(1-C-A*J)/(1+l) for k in high]
    u.extend(A*(J/k)-2*(-1-C-B*H)/(1+r) for k in low)
    endpoint=[(1 if i<len(high) else -1)+k*a for i,(a,k) in enumerate(zip(u,list(high)+list(low)))]
    return G,center,u,endpoint

def cycle_bound(baseline,lo):
    """General edges of a scaled box. Yield (tail, head, intercept, weight)
    for Z_head <= Z_tail + intercept + weight * diameter.
    """
    for v in range(1<<len(lo)):
        d=prod(q for i,q in enumerate(lo) if v&(1<<i))
        for i,q in enumerate(lo):
            if v&(1<<i):continue
            e=v+(1<<i)
            h=d*(1-q)*baseline[i];cost=d*(1+q)/2
            yield e,v,h,cost
            yield v,e,-h,cost
