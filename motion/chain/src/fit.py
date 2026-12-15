"""Diagnostic search for a rational small-chain certificate with a global gain."""
from tune import *
import math
def pilots(w,eta,last=1.0):
    L=1+w*w
    d=[1.]
    for i in range(1,8):
        x=(L*d[-1]-2*(L-1)*eta)*(last if i==7 else 1)
        d.append(math.floor(x*1000-1e-4)/1000)
    return d[:0:-1]+d

def varied(d,e,kind):
    if kind.startswith("fan"):
        reverse=kind.endswith('R')
        a=float(kind[3:-1])
        base=[2**e]*9+[math.ceil(2**e * a**j) for j in range(1,7)]
        if reverse:base.reverse()
        return [(-256,v) for v in base]
    if kind.startswith("tip"):
        reverse=kind.endswith('R')
        a=float(kind[3:-1])
        base=[2**e]*9+[math.ceil(2**e * a**j) for j in range(1,7)]
        base=[6*v if i in (1,3,5,7) else v for i,v in enumerate(base)]
        if reverse:base.reverse()
        return [(-256,v) for v in base]
    return radii(d,e,kind)
def trial(w,d,scale,extra,words,exps=range(18,39,2),full=False):
    pool=list(words)
    orders={}
    for kind in ('flat','sign+','sign-','tip5.1F','tip5.2F','tip5.4F','tip5.2R'):
        for e in (exps if kind in ('flat','sign+','sign-') else range(16,26)):
            lim=varied(d,e,kind)
            if 4*float(scale)*max(max(-u,v) for u,v in lim)>.125:continue
            params=secants(w,d,extra,scale,lim)
            oo,pool=propose(params,3,pool)
            orders.update({s:(e,kind,order) for s,order in oo.items()})
            if not pool:return orders,pool
        if not full and len(pool)>8:return orders,pool
    return orders,pool
def scan():
    targets=['LHLHLHLHLLLLLLL','LHHHHHHLLLLLLLL','HLHHHHHLLLLLLLL','HHHHHHHLLLLLLLL']
    hard=sorted(set(sum(json.load(open('results/tuning_labels.json')).values(),[])))
    table=[]
    for wi in [210,212,214,216,218,208,206]:
        w=wi/100
        for steps in [1,2,3,4,5,6,7]:
            eta=.025*steps
            for last in [1.,.97,.94,.91,.88]:
                d=pilots(w,eta,last)
                if trial(w,d,0,eta,targets)[1]:continue
                low=0;high=8.
                for i in range(9):
                    mid=(low+high)/2
                    if trial(w,d,mid*1e-12,eta,targets)[1]:high=mid
                    else:low=mid
                table.append((eta*low,w,eta,last,low))
    print('proposals',len(table),flush=True)
    top=[]
    best=0.
    for score,w,eta,last,scale in sorted(table,reverse=True):
        if score<=best:break
        d=pilots(w,eta,last)
        rate=scale
        while eta*rate>best and rate>1e-3:
            got,bad=trial(w,d,rate*1e-12,eta,hard,full=True)
            if not bad:
                best=rate*eta
                top.append(dict(score=best,w=w,d=d,eta=eta,last=last,rate=rate,witness=got[targets[0]]))
                print(top[-1],flush=True)
                break
            rate*=.9
    Path("results/front.json").write_text(json.dumps(dict(improvements=top,ranked=sorted(table,reverse=True)),indent=1)+'\n')
if __name__=='__main__':scan()
