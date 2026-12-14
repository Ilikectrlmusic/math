"""Exhaustive fixed assignments with optimal contingent inputs plus adaptive simulations."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from teams import star,silent,adversary
import numpy as np
from itertools import product,combinations_with_replacement
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
import pandas as pd

def game(n,L,slots):
    x,y,B,price,z=star(L)
    count=len(slots)
    base=np.r_[np.ones(n),-np.ones(count-n)]
    d=np.r_[np.full(n,x),np.full(count-n,y)]
    cols={};I=[];J=[];K=[];rhs=[]
    past=[np.nonzero(slots<t)[0] for t in slots]
    for signs in product((-1,1),repeat=count):
        g=1+d*np.array(signs)
        idx=[]
        for j in range(count):
            key=(j,tuple(signs[p] for p in past[j]))
            idx.append(cols.setdefault(key,1+len(cols)))
        for a,b in product(range(count),repeat=2):
            if a==b:continue
            I.extend([len(rhs)]*3);J.extend([0,idx[a],idx[b]]);K.extend([-1.,g[a],-g[b]])
            rhs.append(base[b]-base[a])
    mat=coo_matrix((K,(I,J)),shape=(len(rhs),len(cols)+1)).tocsr()
    out=linprog([1.]+[0.]*len(cols),A_ub=mat,b_ub=rhs,bounds=[(None,None)]*(len(cols)+1),method='highs')
    assert out.success
    assert np.max(mat@out.x-rhs)<1.e-7
    return out.fun,price,len(rhs),len(cols),out.x

def lp_tests():
    rows=[];payload={}
    for L,M,n,m in [(4,2,2,2),(9,1,1,2),(9,2,2,3),(9,3,3,4),(30,2,2,3),
                    (9,2,2,2),(9,2,1,2),(9,3,2,3),(9,3,2,2),(9,2,1,1)]:
        for P,Q in product(combinations_with_replacement(range(1,M+1),n),
                           combinations_with_replacement(range(1,M+1),m)):
            val,price,k,l,sol=game(n,L,np.array(P+Q))
            key='game%03d'%len(rows)
            covered=(n>=M and m>=M+1) or (L<=5 and n>=M and m>=M)
            if covered:assert abs(val-price)<1.e-7,(L,M,P,Q,val,price)
            payload[key]=sol
            rows.append([key,L,M,n,m,''.join(map(str,P)),''.join(map(str,Q)),val,price,k,l,covered])
    d=pd.DataFrame(rows,columns=['key','L','bins','positive','negative','pos','neg','objective',
                                  'silent','constraints','unknowns','covered'])
    print(d.groupby(['L','bins','positive','negative']).agg({'objective':['min','max','size'],'silent':'first'}))
    print('LP count',len(d),'covered',d.covered.sum(),'max error',
            abs(d[d.covered].objective-d[d.covered].silent).max(),flush=True)
    d.to_csv('results/team_lp.csv',index=False)
    np.savez_compressed('results/team_lp.npz',**payload)


def adaptive():
    rows=[];payload={}
    for L in (4,5,6,9,10,30,100):
        for M in (1,2,3,4,8):
            x,y,B,c,z=star(L)
            assert np.isclose(1/(2*(1+z)),silent(L))
            N=2*M+1
            alltr=[]
            for seed in range(128):
                rng=np.random.default_rng(5410000+seed+M*200+L*5000)
                # Three kinds of first actions, including the minimax silent pilot.
                u=2*z/(1-1/L)*np.ones(N)
                if seed%3==1:u*=rng.uniform(-1.5,1.5,N)
                if seed%3==2:u=np.zeros(N)
                if abs(u).max()*(1-1/L)>=1:u*=.9/(abs(u).max()*(1-1/L))
                def decide(j,k,u,a,l,r):
                    seen=np.isfinite(k)
                    bias=k[seen].mean() if seen.any() else .5
                    ids=np.where((~seen)&(rng.uniform(size=N)<(1 if j==M else (.12+.6*bias))))[0]
                    gamma=2*(1-z)-(1+z)/x
                    center=2*z/x+gamma if seed%3==0 else bias-.5
                    action=(center-2*a[ids])*2/(l[ids]+r[ids])
                    return ids,action
                tape,lower=adversary(L,M,u,decide)
                worst=np.ptp(tape[-1])
                first=2+(1-1/L)*abs(u).max()
                assert max(first,worst)>=1/silent(L)-1e-9
                rows.append([L,M,seed,N,first,worst,lower,int((tape[-2]==3).sum())])
                alltr.append(tape)
            payload['L%dM%d'%(L,M)]=np.stack(alltr)
    d=pd.DataFrame(rows,columns=['L','bins','seed_idx','N','first_bound','second','second_bound','late_single'])
    print('online cases',len(d),'last single used',d.late_single.sum(),'min slack',(d.second-d.second_bound).min())
    d.to_csv('results/team_adaptive.csv',index=False)
    np.savez_compressed('results/team_adaptive.npz',**payload)


if __name__=='__main__':
    adaptive()
    lp_tests()
