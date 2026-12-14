import numpy as np
from scipy.optimize import linprog
from itertools import product, permutations
from fractions import Fraction as F

def solve(b,D,order=(0,1,2),full=False):
    n=len(order)
    V={};rows=[];rhs=[]
    for sign in product([-1,1],repeat=n):
        p=[V.setdefault((j,sign[:j]),1+len(V)) for j in range(n)]
        for i,j in permutations(range(n),2):
            a=order[i];c=order[j]
            rows.append({0:-1.,p[i]:1+D[a]*sign[i],p[j]:-1-D[c]*sign[j]})
            rhs.append(b[c]-b[a])
    mat=np.zeros((len(rows),len(V)+1))
    for i,row in enumerate(rows):
        for k,v in row.items():mat[i,k]=v
    out=linprog([1.]+len(V)*[0.],mat,rhs,bounds=(None,None))
    if full:return out.x,mat,out.ineqlin.marginals,out.slack
    return out.fun
if __name__=='__main__':
 for L in [3.1,4.,4.75,9.,30.]:
    d=(L-1)/(L+1)
    for m in [-1,-.8,-.6,-.4,-.2,0]:
        b=[1,m,-1]
        vals=[solve(b,[d]*3,o) for o in permutations(range(3))]
        print(L,m,*(round(v,6) for v in vals),F(min(vals)).limit_denominator(100000))
