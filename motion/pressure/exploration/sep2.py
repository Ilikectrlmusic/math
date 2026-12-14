from linear import *
import numpy as np
from scipy.optimize import linprog
from scipy.linalg import block_diag
from scipy.sparse import block_diag as bd,hstack,vstack,csr_matrix
def norm(a):return np.array(a,float)/np.max(np.abs(np.array(a,float)),axis=1)[:,None]
def main(w):
 L=w*w+1
 I=np.eye(7)
 b=list(I)
 for j in range(6):
    b +=[L*I[j]-I[j+1],L*I[j+1]-I[j]]
 m=families(w,'HHHLLLL')
 A=[norm(b+list(c)).T for c,order in m]
 M=bd(A)
 a,b,c=(I[:3]-I[:-4:-1])
 P=hstack((M,csr_matrix(np.tile(np.array([a,b]).T,(len(m),1)))))
 obj=np.zeros(P.shape[1])
 r=linprog(obj,A_eq=P,b_eq=np.tile(c,len(m)),bounds=[(0,None)]*M.shape[1]+[(-0.5/L**2,-0.5/L**2),(-1/L,-1/L)])
 print(w,r.message, -r.x[-2:] if r.success else '',flush=True)
 if r.success:
    p=c-r.x[-2]*a-r.x[-1]*b
    print(p)
    idx=0
    for z,j in zip(A,m):
        size=z.shape[1]
        u=r.x[idx:idx+size]
        if idx==0 or len(j[0])<2: print(j[1],np.where(u>0)[0],sorted(j[0])[:2])
        idx+=size
for w in [3,4,5,6,8,10,30]:
 main(w)
