"""Eliminate in reverse order, exact coefficients, recomputed paths."""
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import json
inf=float('inf')

def check(w,word,d,order,trace=False):
    L=1+w*w;q=1/L;B=1/(w-1);r=1/(1+w*w*B)
    assert w>2 and type(w)==Q
    F=[(q,-q*v) if letter=='H' else (1/r,B*v/r) for letter,v in zip(word,d)]
    def path(i,j):
        scale,dc=Q(1),Q(0)
        for x in range(i,j,1 if i<j else -1):
            a,b=F[x]
            scale=a*scale;dc=a*dc+b
        return scale,dc
    n=len(word)
    assert len(d)==len(order)==n
    assert min(d)>0 and all(x*q<y<x*L for x,y in zip(d,d[1:]))
    live=list(range(n))
    low=[-inf]*n
    high=[inf]*n
    for x in sorted(range(n),key=lambda i:(order[i],i)):
        idx=live.index(x)
        if not low[x]<high[x]:
            if trace:print('infeasible',x,low[x],high[x])
            return False
        nei=([] if idx==0 else [live[idx-1]])+live[idx+1:idx+2]
        for y in nei:
            a,b=path(x,y);c,e=path(y,x)
            if low[x]!=-inf:low[y]=max(low[y],a*low[x]+b)
            if high[x]!=inf:high[y]=min(high[y],(high[x]-e)/c)
            if order[x]==order[y]:
                m=a*c;f=a*e+b
                if m<1:low[y]=max(low[y],f/(1-m))
                elif m>1:high[y]=min(high[y],f/(1-m))
                elif f>=0:return False
        live.pop(idx)
    return True
if __name__=='__main__':
    rows=json.load(open("results/critical.json"))
    w=Q(rows['w']);d=rows["d"];R=rows['R']
    full=list(product('HL',repeat=len(d)))
    n=0
    for t in full:
        s=''.join(t)
        if s.count('L')-len([a for a in s.split('H') if a])!=len(d)//2:continue
        n+=1
        k=min(s,s[::-1])
        o=rows['orders'][k]
        if k!=s:o=o[::-1]
        assert set(o)<=set('123'[:R]) and check(w,s,d,o,True),(s,o)
    assert n>0 and len(full)==2**len(d)
    print(n,'exactly verified of',len(full),'other words covered by majority')
