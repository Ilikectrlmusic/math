"""Affine finite-width endpoint game on a path. Implement exact elimination and recovery."""
from dataclasses import dataclass
from fractions import Fraction
from typing import Any
from schedule import choose

class Infeasible(ValueError):pass

def combine(f,g):
    """f(g(x))."""
    a,b=f;c,d=g
    return a*c,a*d+b

def evaluate(f,x):
    return f[0]*x+f[1]

def inverse(f,x):
    return (x-f[1])/f[0]

def sweep(word, w, deficits, extra, bound, order=None, store=True):
    """Construct policy for *closed* x_j >= F_i(x_i)+extra; use extra positive.
    limit magnitude at each vertex by a box. Preserve Fraction when w is Fraction.
    """
    order=choose(word).ranks if order is None else order
    n=len(word)
    assert len(order)==len(deficits)==n
    q=1/(1+w*w); r=(w-1)/(w*w+w-1); B=1/(w-1)
    F=[(q, extra-q*d) if letter=='H' else (1/r, (B/r)*d+extra) for letter,d in zip(word,deficits)]
    return project(F,order,[(-bound,bound)]*n,store)
def project(F,order,boxes,store=True):
    n=len(F)
    assert len(order)==len(boxes)==n
    # Active edges in a linked list. leftward[i] maps i to left[i].
    left=list(range(-1,n-1));right=list(range(1,n+1));right[-1]=-1
    leftward=F.copy();rightward=F.copy()
    low=[p[0] for p in boxes]; high=[p[1] for p in boxes]
    rows=[]
    for i in sorted(range(n),key=lambda u:order[u]):
        if low[i]>high[i]:
            if not store:return False
            raise Infeasible((i,low[i],high[i]))
        a,b=left[i],right[i]
        gates=[]
        for j,f,g in ((a,leftward[i],rightward[a]),(b,rightward[i],leftward[b])):
            if j<0:continue
            low[j]=max(low[j],evaluate(f,low[i]))
            high[j]=min(high[j],inverse(g,high[i]))
            if order[i]==order[j]:
                m,c=combine(f,g)
                if m<1:low[j]=max(low[j],c/(1-m))
                elif m>1:high[j]=min(high[j],c/(1-m))
                elif c>0:
                    if not store:return False
                    raise Infeasible((i,j,m,c))
            if store:gates.append((j,f,g,order[i]==order[j]))
        if store:rows.append((order[i],i,low[i],high[i],tuple(gates)))
        if a>=0:
            right[a]=b
            if b>=0:rightward[a]=combine(rightward[i],rightward[a])
        if b>=0:
            left[b]=a
            if a>=0:leftward[b]=combine(leftward[i],leftward[b])
    if not store:return True
    return list(reversed(rows))

def compile_plan(rows):
    """Group same-layer commands. Larger rank goes first."""
    batches={}
    for rank,i,l,h,gates in rows:
        assert l<=h
        batches.setdefault(rank,[]).append((i,l,h,gates))
    return list(batches.values())

def decide(batch,values,responses):
    """Each response is None (pending), 0 (small), or 1 (large)."""
    for i,l,h,gates in batch:
        for j,f,g,tied in gates:
            assert values[j] is not None
            if tied:
                assert responses[j] is None
            else:
                assert responses[j] in (0,1)
            if tied or responses[j]==1:l=max(l,evaluate(g,values[j]))
            if tied or responses[j]==0:h=min(h,inverse(f,values[j]))
        assert l<=h,(i,l,h)
        # Choose the least absolute admissible command for smaller excursions.
        values[i]=min(h,max(l,l*0))

def play(program,responses):
    n=len(responses);values=[None]*n;seen=[None]*n
    for batch in program:
        decide(batch,values,seen)
        for i,*_ in batch:seen[i]=responses[i]
    return values
