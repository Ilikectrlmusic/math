"""Exact check of path weights, peer-only construction and an independent cycle LP."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from fractions import Fraction as F
from itertools import product
import pandas as pd,numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
from oracle import coefficient,solve,cycle_bound
from cube import cube
def exact(m,n,l,r):
    d=m+n
    C=coefficient(l,r,m,n)
    actions={}
    for v in range(1<<d):
        gains=[q if not v&(1<<i) else F(1) for i,q in enumerate([l]*m+[r]*n)]
        g,c,u,w=solve(l,r,gains[:m],gains[m:])
        assert g==C and 2*max(abs(x-c) for x in w)<=C
        for i in range(d):
            if v&(1<<i):assert actions[v-(1<<i)][i]==u[i]
        actions[v]=u
    def path(order):
        f=F(1);p=F(0);w=F(0)
        for i in order:
            q=l if i<m else r
            p+=f*(1-q)*(1 if i<m else -1)
            w+=f*(1+q)/2
            f*=q
        return p,w
    a,b=path(list(range(d)));c,e=path(list(reversed(range(d))))
    assert (a-c)/(b+e)==C
    return str(C)
def potential(a,k):
    n=len(k);rows=[];cols=[];vals=[];rhs=[]
    for tail,head,f,w in cycle_bound(a,k):
        rows.extend([len(rhs)]*3);cols.extend([0,1+head,1+tail]);vals.extend([-w,1.,-1.]);rhs.append(f)
    A=coo_matrix((vals,(rows,cols)),shape=(len(rhs),1+(1<<n))).tocsr()
    out=linprog([1.]+[0.]*(1<<n),A_ub=A,b_ub=rhs,bounds=[(None,None)]*A.shape[1],
                method='highs',options=dict(primal_feasibility_tolerance=1.e-9,dual_feasibility_tolerance=1.e-9))
    assert out.success and max(A@out.x-rhs)<1.e-7
    return out.fun
def main():
    rows=[]
    for l,r in [(F(1,4),F(1,4)),(F(1,9),F(1,9)),(F(8,25),F(63,100)),(F(7,10),F(4,25))]:
        for m in range(1,5):
            for n in range(1,5):rows.append([m,n,str(l),str(r),exact(m,n,l,r),2**(m+n)])
    df=pd.DataFrame(rows,columns=['high','low','l','r','diameter','vertices'])
    print('exact',len(df),'vertices',df.vertices.sum())
    df.to_csv('results/identity.csv',index=False)
    rows=[];rng=np.random.default_rng(377013)
    for n in range(2,8):
        for i in range(10):
            b=rng.uniform(-4,4,n);k=rng.uniform(.09,.91,n)
            g=potential(b,k)
            z=cube(n,0,k,1.,b)[0]
            rows.append([n,i,g,z,abs(g-z)])
    df=pd.DataFrame(rows,columns=['N','index','potential','impulse','gap'])
    print('unequal gains',len(df),'max gap',df.gap.max())
    assert df.gap.max()<1.e-7
    df.to_csv('results/potential.csv',index=False)
if __name__=='__main__':main()
