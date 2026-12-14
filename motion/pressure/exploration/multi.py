from seven import *
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import block_diag as bd,hstack,vstack,csr_matrix
def norm(a):
    a=np.array(a,float)
    return a/np.max(abs(a),axis=1)[:,None]
def solve(sign,modes):
    blocks=[];sizes=[];n=len(modes)
    for m in modes:
        blocks.append([norm(a).T for a in cases(sign,m) if a])
        sizes.append(len(blocks[-1]))
    A=bd([a for b in blocks for a in b],format='csc')
    T=bd([np.tile(np.eye(8),(count,1)) for count in sizes])
    B=vstack([hstack([A,-T]),hstack([csr_matrix((8,A.shape[1])),np.tile(np.eye(8),(1,n))])])
    obj=np.ones(B.shape[1]);obj[-8*n:]=0
    tar=np.zeros(B.shape[0]);tar[-8]=-1
    r=linprog(obj,A_eq=B,b_eq=tar,bounds=[(0,None)]*A.shape[1]+[(None,None)]*(8*n),method='highs')
    if not r.success:return
    return r.x[-8*n:].reshape(-1,8),blocks,r.x[:-8*n]
if __name__=='__main__':
    for sign in signatures():
        if sign[1:6]!=(-1,1,1,1,-1):continue
        for M in [[(r,f,c) for r in [0,1] for f in [0,1] for c in choices] for choices in [[0],[1],[0,1]]]:
            res=solve(sign,M)
            print(sign,len(M),None if res is None else res[0],flush=True)
            if res:break
