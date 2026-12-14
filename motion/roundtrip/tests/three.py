"""Smaller-team lower bounds from two antipodes and a middle observation.
Postponed pulses get full information on all first-window gains. For t<1/2
even the other late gains are revealed to each late actor. Never its own.
"""
from pathlib import Path
import sys
import numpy as np
from itertools import product
from fractions import Fraction as F
from scipy.optimize import linprog
import pandas as pd

def bound(L,t):
    return min(2*(L-1)/(L+1),1+(L-3)*t/(L-1+t*(1+1/L)))

def optimize(L,t,first,alpha=(1.,0.,-1.),free=False):
    # End impulse x_i and interim impulse t*f_i. 0<=f_i/x_i<=1
    # whenever x_i is an early motion. Relaxing the sign constraint
    # completely would invalidate the single extreme bound.
    n=len(alpha)
    early=[i for i in range(n) if (first>>i)&1]
    late=[i for i in range(n) if i not in early]
    best=np.inf
    scenarios=list(product([1/L,1],repeat=n))
    for signs in product([-1,1],repeat=len(early)):
        cols={};rows=[];rhs=[]
        def get(key):return cols.setdefault(key,len(cols)+1)
        for i,s in zip(early,signs):
            rows.append({get(('f',i)):-s});rhs.append(0.)
            rows.append({get(('f',i)):s,get(('x',i)):-s});rhs.append(0.)
        for gains in scenarios:
            idx=[]
            for i in range(n):
                if i in early:idx.append(get(('x',i)))
                else:
                    known=tuple(gains[j] for j in range(n) if j!=i and (free or t<.5 or j in early))
                    idx.append(get((i,known)))
            for i,j in product(range(n),repeat=2):
                if i==j:continue
                d=alpha[j]-alpha[i]
                row={0:-1}
                if i in early:row[get(('f',i))]=t*gains[i]
                if j in early:row[get(('f',j))]=-t*gains[j]
                rows.append(row);rhs.append((1+t)*d)
                rows.append({0:-1,idx[i]:gains[i],idx[j]:-gains[j]});rhs.append(2*d)
        mat=np.zeros((len(rows),len(cols)+1))
        for i,row in enumerate(rows):
            for k,v in row.items():mat[i,k]=v
        res=linprog([1.]+[0.]*len(cols),A_ub=mat,b_ub=rhs,bounds=[(None,None)]*(len(cols)+1),method='highs')
        assert res.success
        assert np.max(mat@res.x-rhs)<1.e-7
        best=min(best,res.fun)
    return max(best,np.ptp(alpha))

def main():
    assert bound(F(9),F(13,20))==F(1136,785)
    print('exact',bound(F(9),F(13,20)),(1+1/bound(F(9),F(13,20)))/4)
    rows=[];rng=np.random.default_rng(6412401)
    for L in [3.1,3.35,4.,5.,6.,9.,30.]:
        for t in [.05,.25,.49,.5,.55,.59,.65,.75,.8,.9,1.]:
            for free in ([True,False] if t>=.5 else [True]):
                x=[optimize(L,t,first,free=free)/2 for first in range(8)]
                base=bound(L,t)
                assert min(x)>=base-1.e-8
                rows.append([L,t,free,base,min(x),*x])
    df=pd.DataFrame(rows,columns=['L','t','free','bound','lp']+[f'early_{i}' for i in range(8)])
    df.to_csv('results/three.csv',index=False)
    print(df.query('L in [4,9] and free==False').round(5).to_string(index=False))
    print('cases',len(df),'LPs',len(df)*27,'max free slack',abs(df[df.free].lp-df[df.free].bound).max())
if __name__=='__main__':main()

def four():
    rows=[]
    for L,t in [(3.2,.08),(3.2,.2),(4,.3),(4,.35),(4.9,.5),(9,.25),(9,.75),(9,.9)]:
        b=min(2*(L-1)/(L+1),(L-1)*(1+t)/(L-1+t))
        x=[optimize(L,t,i,(1.,1.,-1.,-1.),True)/2 for i in range(16)]
        assert min(x)>=b-1.e-7
        rows.append([L,t,b,min(x),*x])
    pd.DataFrame(rows,columns=['L','t','bound','lp']+[f'early_{i}' for i in range(16)]).to_csv('results/four.csv',index=False)
    print('four-agent cases',len(rows),'LPs',len(rows)*81)

if __name__=='__main__':four()
