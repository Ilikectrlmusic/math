"""Independent enumeration of all pairs of ranks, using only one orientation per pair."""
from pathlib import Path
import json
from math import isqrt
from collections import Counter


def verify(rows):
    import numpy as np
    a=np.asarray(rows,dtype=np.int32)
    p,n=a.shape
    assert p<=31
    assert (n-1)*(n-2)<1<<p<=n*(n-1)
    assert np.all(np.sort(a,axis=1)==np.arange(n))
    if p==1:
        return 2,1,1,0,0,0,0
    # Orient comparisons by increasing rank in the first coordinate.
    order=np.argsort(a[0,:-1])
    a=np.ascontiguousarray(a[:,np.r_[order,n-1]])
    m=n-1
    seen=np.zeros(1<<(p-1),dtype=np.bool_)
    for start in range(0,m,64):
        stop=min(start+64,m)
        g=np.zeros((stop-start,m-start),dtype=np.uint32)
        for row in a[1:]:
            np.left_shift(g,1,out=g)
            np.bitwise_or(g,row[start:stop,None] > row[None,start:m],out=g)
        for t,part in enumerate(g):
            seen[part[t+1:]]=True
    nc=int(np.count_nonzero(seen))
    assert nc==m*(m-1)//2
    extra={}
    for j in range(m):
        sign=tuple(int(x) for x in a[:,j]<a[:,-1])
        c=int(''.join(str(v^sign[0]) for v in sign[1:]),2)
        extra.setdefault(c,[]).append(sign)
    unique=sum(not seen[c] for c in extra)
    total=nc+unique
    assert total==len(seen)
    if 2*unique>=m:
        assert unique==len(extra)
        assert all(len(v)<=2 and len(set(v))==1 for v in extra.values())
    nxt=isqrt(1+4*(1<<(p+2)))
    return n,total,nc,unique,len(extra),max(map(len,extra.values())),(1+nxt)//2-2*m


if __name__=='__main__':
    import sys
    from .optimal import optimal
    assert __debug__
    print('axes,N,classes,distinct_core_pairs,holes,star_classes,max_star_multiplicity,next_core_minus_double')
    for p in range(1,int(sys.argv[1])+1):
        rows=optimal(p)
        values=verify(rows)
        print(p,*values,sep=',',flush=True)
        if p in (7,9,11,13,15,17,19):
            Path(f'results/ranks{p}.json').write_text(json.dumps(rows,separators=(',',':'))+'\n')
