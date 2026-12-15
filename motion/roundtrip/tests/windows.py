"""Irregular disclosure times. Time in integer ticks, from 0 inclusive to 100 exclusive.
The controller can read all released gains immediately, and decide who moves next.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import numpy as np,pandas as pd
from teams import star,orient
from scipy.sparse.csgraph import shortest_path

def partition(weights,L,ordered):
    total=np.sum(weights)
    n=np.searchsorted(np.cumsum(weights[ordered]),100)+1
    rest=weights[ordered[n:]]
    return n, len(rest)>0 and sum(rest)-(max(rest) if L>5 else 0)>=100

def trial(rng,L,weights,pattern):
    x,y,B,c,z=star(L)
    N=len(weights)
    u=np.full(N,2*z/(1-1/L)) if pattern!=2 else rng.uniform(-1,1,N)
    if sum(weights[u>=0])<100:u=-u
    order=np.argsort(-u)
    n,yes=partition(weights,L,order)
    assert yes and u[order[n-1]]>=0
    w=weights[order];u=u[order]
    high=np.arange(N)<n
    l=1/L;Z=abs(u)*(1-l)/2;P=u*(1+l)/2
    alpha=np.where(high,P+1-Z,np.where(u>=0,P-1-Z*(1-2*B),P-1+Z))
    lo=np.full(N,l)
    hi=np.where(high,1.,l+(1-l)*B)
    assert max(np.max(abs(k*u-alpha)) for k in [lo,hi])<1+1.e-10
    t=np.full(N,-1);gain=np.full(N,np.nan);released=np.zeros(N,bool)
    cmd=np.zeros(N);role=np.zeros(N,int)
    for now in range(101):
        if now<100:
            expired=(t>=0)&(t+w<=now)&(~released)
            gain[expired&np.isnan(gain)]=l
            released|=expired
            # Adaptive topology-free decision. Only released data affect it.
            public=(2*alpha+cmd*gain)[released]
            target=np.mean(public) if public.size else 0.
            p=.004 if pattern==1 else .045
            ids=np.where((t<0)&(rng.random(N)<p+.012*(target>0)))[0]
            if pattern==3:
                ids=np.where(np.r_[np.arange(n),np.arange(N-n)]*60==now)[0]
            cmd[ids]=(target-2*alpha[ids])*2/(lo[ids]+hi[ids])
            cmd[ids]+=rng.normal(size=len(ids))*.018
        else:
            ids=np.where(t<0)[0] # dummy actions before final pending disclosures
        t[ids]=now
        for group,sign,key in [(high,1,1),(~high,-1,2)]:
            if np.any(role==key):continue
            pairs=np.where(group&(~released)&(t>=0))[0]
            if len(pairs)<2:continue
            i,j=pairs[:2]
            i,j=orient(i,j,sign,alpha,cmd,lo,hi)
            gain[i]=l;gain[j]=hi[j];role[[i,j]]=key
    single=[]
    for r in [1,2]:
        if (role==r).any():continue
        ids=np.where((high==(r==1))&(~released))[0]
        assert len(ids)==1
        single.append(ids[0])
    if L>5:assert (role==2).sum()==2
    # Pick pending endpoints to maximize diameter; no feedback is possible.
    best=None
    from itertools import product
    for values in product([0,1],repeat=len(single)):
        K=np.nan_to_num(gain,nan=l)
        for i,j in zip(single,values):K[i]=hi[i] if j else l
        v=2*alpha+K*cmd
        if best is None or np.ptp(v)>best[0]:best=(np.ptp(v),K,v)
    bound=2*(1-Z.max()*B)*c
    assert best[0]>=bound-1.e-10
    return np.stack([u,w,alpha,lo,hi,t,cmd,best[1],role,best[2]]),[n,len(single),best[0],bound]

def main():
    # Equal impulses with unequal slopes defeat the original tie rule.
    alpha=np.array([1.,1.1]);cmd=np.full(2,-2/9);lo=np.full(2,.1);hi=np.ones(2)
    old=2*alpha+np.array([.1,1.])*cmd
    assert old.mean()+np.ptp(old)*11/18<2.
    assert orient(0,1,1,alpha,cmd,lo,hi)==(1,0)
    print("ordering counterexample",old,"lower bound",2.)
    # Five leaves with a faster hub outside the constrained subset.
    A=np.zeros((6,6));A[-1,:5]=[21,38,39,40,42];A[:5,-1]=[20,37,38,39,41]
    dist=shortest_path(A)[:5,:5]
    np.fill_diagonal(dist,np.inf)
    weights=dist.min(axis=1).astype(int)
    from itertools import permutations
    schemes=[(9,weights),(9,[41,60,62,67,69]),(4,[44,56,63,77]),(30,[24,31,45,52,58,62,65])]
    rng=np.random.default_rng(850015)
    rows=[];tapes={}
    for L,w in schemes:
        w=np.array(w)
        print('L, outbound, fastest',L,w,min(w))
        assert all(partition(w,L,list(o))[1] for o in permutations(range(len(w))))
        for pattern in range(4):
            for j in range(128):
                arr,row=trial(rng,L,w,pattern)
                key='trial%04d'%len(rows)
                tapes[key]=arr
                rows.append([key,L,','.join(map(str,w)),pattern,*row])
    df=pd.DataFrame(rows,columns=['key','L','ticks','pattern','high','pending','span','bound'])
    print('windows',len(rows),'minimum slack',min(df.span-df.bound),'singles',df.pending.value_counts())
    df.to_csv('results/windows.csv',index=False)
    np.savez_compressed('results/windows.npz',**tapes)
if __name__=='__main__':main()
