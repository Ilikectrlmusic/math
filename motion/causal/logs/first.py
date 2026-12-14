from itertools import product,permutations
from scipy.optimize import linprog
from scales import value
import numpy as np

def solve(b,q,goal=None,full=False):
    n=len(b)
    V={};rows=[];rhs=[];bounds=[(0,None)]
    margin=max(0.,goal-.5) if goal else 0.
    for sign in product([q,1.],repeat=n):
        p=[]
        for j in range(n):
            key=(j,sign[:j])
            if key not in V:
                V[key]=len(V)+1
                bounds.append((None,None) if j>0 else (margin/q,None) if b[j]==0. else ((None,-margin) if b[j]==1 else (None,None)))
            p.append(V[key])
        for i,j in permutations(range(n),2):
            rows.append({0:-1.,p[i]:sign[i],p[j]:-sign[j]})
            rhs.append(b[j]-b[i])
    mat=np.zeros((len(rows),len(V)+1))
    for i,row in enumerate(rows):
        for k,v in row.items():mat[i,k]=v
    out=linprog([1.]+len(V)*[0.],mat,rhs,bounds=bounds,method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
    if full:return out,V,mat
    return out.fun
if __name__=='__main__':
 for L in [3.01,3.5,4.,4.75,5.,5.5,6.,7.,9.]:
    q=1/L
    for n in [3,4,5,6]:
        c=max(value(q,n//2,n-n//2),.5)
        if n==3: cases=[(1,0,0),(1,0,.5),(0,1,1),(0,1,.5)]
        else:cases=[m*(1,)+(n-m)*(0,) for m in range(1,n)]
        print(L,n,round(c,6),*(round(solve(b,q,c)-c,6) for b in cases),flush=True)
