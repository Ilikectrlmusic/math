"""All-other-gains oracle. Sparse LP checks against two path orders."""
import numpy as np,pandas as pd
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from teams import star,silent

from oracle import coefficient

def cube(m,n,l,r,a=None):
    N=m+n
    lo=np.r_[np.full(m,l),np.full(n,r)] if np.ndim(l)==0 else np.array(l)
    assert len(lo)==N
    if a is None:a=np.r_[np.ones(m),-np.ones(n)]
    # One variable per undirected cube edge. Each vertex has its own free
    # lower endpoint, plus a common diameter. Exclude all dependence on own gain.
    rows=[];cols=[];vals=[];rhs=[]
    stride=1<<N
    for v in range(stride):
        for i in range(N):
            z=1<<i
            power=1. if v&z else lo[i]
            edge=1+stride+i*(stride//2)+(v&(z-1))+((v>>(i+1))<<i)
            rows.extend([len(rhs)]*3)
            cols.extend([0,edge,1+v]);vals.extend([-1.,power,-1.])
            rhs.append(-a[i])
            rows.extend([len(rhs)]*2)
            cols.extend([edge,1+v]);vals.extend([-power,1.])
            rhs.append(a[i])
    mat=coo_matrix((vals,(rows,cols)),shape=(len(rhs),1+stride+N*(stride//2))).tocsr()
    res=linprog([1.]+[0.]*(mat.shape[1]-1),A_ub=mat,b_ub=rhs,bounds=[(None,None)]*mat.shape[1],
                method='highs',options=dict(primal_feasibility_tolerance=1.e-9,dual_feasibility_tolerance=1.e-9))
    assert res.success and np.max(mat@res.x-rhs)<1.e-7
    return res.fun,res.x

def main():
    rng=np.random.default_rng(734731)
    rows=[];tape={}
    for l,r in [(1/4,1/4),(1/9,1/9),(1/9,1/(1+8/(np.sqrt(8)-1))),(.32,.63),(.7,.16),(.5,.5)]:
        for m,n in [(1,1),(1,2),(2,1),(1,3),(2,2),(2,3),(3,2),(3,3),(3,4),(4,4)]:
            for hetero in (False,True):
                a=np.r_[1+rng.random(m),-1-rng.random(n)] if hetero else None
                obj,v=cube(m,n,l,r,a)
                c=coefficient(l,r,m,n)
                key='c%03d'%len(rows)
                tape[key]=v
                rows.append([key,l,r,m,n,hetero,obj,c,obj-c])
                if not hetero:assert abs(obj-c)<1.e-7
                assert obj>=c-1.e-7,(l,r,m,n,hetero,obj,c,a)
    d=pd.DataFrame(rows,columns=['key','l','r','high','low','heterogeneous','lp','path','gap'])
    print(d[~d.heterogeneous].sort_values('gap').tail(10).to_string(index=False))
    print('cases',len(d),'worst lower slack',min(d.gap),flush=True)
    np.savez_compressed('results/cube.npz',**tape)
    d.to_csv('results/cube.csv',index=False)
    rows=[]
    for L in [4,5,9,30,100]:
        x,y,B,c,z=star(L)
        l=1/L;r=1/(1+(L-1)*B)
        for N in range(2,41):
            m=N//2;n=N-m
            C=coefficient(l,r,m,n)
            h=(1+B*C)/(2*C*(1+B)) if C>1 else .5
            assert h>=silent(L)-1.e-12
            rows.append([L,N,C,h,silent(L),h-silent(L),((1+l)/(1-l)*r**n/(1-r**n)+(1+r)/(1-r)*l**m/(1-l**m))/(4*(1+B))])
    d=pd.DataFrame(rows,columns=['L','N','C','upper','silent','gap','bound'])
    assert np.max(d.gap-d.bound)<1.e-12
    print(d.query('L==9 and N in [2,3,4,5,6,8,10,12,16,20]').to_string(index=False))
    d.to_csv('results/decay.csv',index=False)

if __name__=='__main__':main()
