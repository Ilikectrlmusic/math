"""Exhaustive confusion graphs. Replay every legal channel mask, using decoded
commands, on the archived plant and observation noise for h=0.2.
"""
from itertools import combinations,product
from pathlib import Path
import numpy as np

import pandas as pd
import json
def masks(kind):
    for mask in product((0,1),repeat=4):
        if (kind=='free' or (kind=='count' and sum(mask)>=2) or
            (kind=='adjacent' and all(i+j for i,j in zip(mask,mask[1:]))) or
            (kind=='full' and all(mask))):yield mask
def read(w,m):return tuple(x if ok else -1 for x,ok in zip(w,m))
def codebook(kind):
    ms=list(masks(kind))
    words=list(product((0,1),repeat=4))
    possible={w:set(read(w,m) for m in ms) for w in words}
    compat={w:set() for w in words}
    for w,v in combinations(words,2):
        if possible[w].isdisjoint(possible[v]):compat[w].add(v);compat[v].add(w)
    max_sets=[]
    for bits in range(1,1<<len(words)):
        S={w for i,w in enumerate(words) if bits>>i&1}
        if all(S-{v}<=compat[v] for v in S) and not any(S<=compat[v] for v in set(words)-S):
            max_sets.append(S)
    C=min(tuple(sorted(x)) for x in max_sets if len(x)==max(map(len,max_sets)))
    decode={y:i for i,w in enumerate(C) for y in possible[w]}
    return ms,C,decode,len(max_sets)

def main():
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
    from single import r,shrink,switch,U
    table=pd.read_csv('results/single_summary.csv')
    books={};checks=[]
    for kind,number in [('free',1),('count',2),('adjacent',4),('full',16)]:
        ms,C,decode,total=codebook(kind)
        L=len(C);assert L==number
        books[kind]=dict(masks=ms,code=C,maximal_cliques=total,
                decode=[(y,j) for y,j in sorted(decode.items())])
        for mask in ms:
            for i,w in enumerate(C):assert decode[read(w,mask)]==i
        print(kind,'masks',len(ms),'L',L,'cliques',total,'code',C[:4])
        for row in table[(table.h==.2)&(table.L==L)&(table.policy=='design')].itertuples():
            with np.load('results/scalar_%02d.npz'%row.id) as bundle:
                theta=bundle['plant'].astype(r)
                v=bundle['trace'].astype(r);t=bundle['times'].astype(r)
                hat=bundle['pilot'].astype(r);sent=bundle['send'].astype(r).astype(int)
                sig=bundle['noise'].astype(r)
            a,f=theta[:,1,0],theta[:,1,1]
            for mask in ms:
                received=np.array([decode[read(C[j],mask)] for j in sent],dtype=r)
                assert np.array_equal(received,sent)
                g=U*(1-r('.2'));b=g-(2*received+1)*g/L;d=U-g/L
                y=v[2,:,1,2].copy();P=v[2,:,1,5].copy()
                for k,sgn in enumerate((1,-1),3):
                    u=hat[:,1,1]+hat[:,1,0]*shrink*(b+sgn*d)
                    assert np.max(abs(u-v[k,:,1,0]))<1.e-18
                    y+=(t[k]-t[k-1])*(u-f)/a;P+=u*(t[k]-t[k-1])
                    assert np.max(abs(y-v[k,:,1,2]))<1.e-18
                    if k==3:y0=y+sig[:,k,1];P0=P.copy()
                af=(P0-switch*P)/(y0-switch*(y+sig[:,4,1]))
                ff=P-af*(y+sig[:,4,1])
                peak=np.maximum(abs(af-a),abs(ff-f)).max()/r('1e-13')
                checks.append(dict(kind=kind,mask=''.join(map(str,mask)),id=row.id,L=L,
                       trials=len(y),case=row.case,arm2_peak=peak,whole_peak=row.peak))
                assert peak<=row.peak+.0001
    pd.DataFrame(checks).to_csv('results/masks.csv',index=False)
    Path('results/codes.json').write_text(json.dumps(books,indent=2)+'\n')
    print('receiver runs',sum(q['trials'] for q in checks))
if __name__=='__main__':main()
