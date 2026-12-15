"""Search amplitude envelopes. Rejecting a candidate never proves physical failure."""
from collections import Counter
import json
from pathlib import Path
import argparse
from fractions import Fraction as Q

from search import propose,secants,labels,key,library

def radii(d,e,kind="flat"):
    if kind=="flat":return [(-2**e,2**e)]*len(d)
    if kind=="sign+":return [(-2**10,2**e)]*len(d)
    if kind=="sign-":return [(-2**e,2**10)]*len(d)
    if kind=="sqrt":return [(-max(2**10,int(2**e*(x/d[0])**.5)),max(2**10,int(2**e*(x/d[0])**.5))) for x in d]
    raise ValueError(kind)
def select(w,d,scale,extra,words,exps,kinds=("flat",)):
    pool=list(words)
    orders={}
    for e in exps:
        for kind in kinds:
            lim=radii(d,e,kind)
            if 4*float(scale)*2**e>.125:continue
            params=secants(w,d,extra,scale,lim)
            got,pool=propose(params,3,pool)
            orders.update({s:(e,kind,order) for s,order in got.items()})
            if not pool:return orders,pool
    return orders,pool

def profile(w=2.1,p=5,extra=.01):
    d=[p**abs(i-7) for i in range(15)]
    orders,bad=select(w,d,0.,extra,labels(15),range(18,40,2))
    hist=Counter(e for e,kind,o in orders.values())
    print('linear limits',w,p,extra,dict(hist),len(bad))
    hard=[s for s,(e,kind,o) in orders.items() if e>=24]+bad
    if len(hard)>400:hard=hard[-400:]
    for t in range(-20,-8):
        got,fail=select(w,d,10.**t,extra,hard,range(16,40),("flat","sign+","sign-"))
        print('scale',t,'bad',len(fail),'of',len(hard),*fail[:3],flush=True)
    return hard
if __name__=='__main__':
    library()
    out={}
    for w,p in [(2.1,5),(2.05,5),(2.15,5.5),(2.2,5.8)]:
        out[str(w)]=profile(w,p)
    Path("results/tuning_labels.json").write_text(json.dumps(out,indent=2)+'\n')
