from signed2 import *
from scipy.sparse import block_diag as bd,hstack,vstack,csr_matrix
import signed
import sys
def solve(w,sign,meth):
    def get(s):
        if meth==0:e,t,a=data(w,s)
        if meth==1:e,t,a=signed.data(w,s)
        rows=[project(a,7,order) for order in masks(7)]
        return [norm(e+r) for r in rows if r is not None]
    r1=get(sign)
    r2=get(sign[::-1])
    r2=[z[:,[0,7,6,5,4,3,2,1]] for z in r2]
    # sum w_j row_j = T resp -T. Require T strictly nonzero by removing .0001 times constant.
    A=bd([x.T for x in r1+r2],format='csc')
    B=vstack([csr_matrix(-np.eye(8))]*len(r1)+[csr_matrix(np.eye(8))]*len(r2),format='csc')
    obj=np.ones(A.shape[1]+8);obj[-8:]=0
    tar=np.tile([1]+7*[0],B.shape[0]//8)
    r=linprog(obj,A_eq=hstack([A,B]),b_eq=-tar,bounds=[(0,None)]*A.shape[1]+[(None,None)]*8,method='highs')
    return r
if __name__=='__main__':
    for sig in product((1,-1),repeat=6):
        signs=sig[:3]+(1,)+sig[3:]
        if signs>signs[::-1] or min(signs)>0:continue
        for method in [0,1]:
            r=solve(3,tuple(-u for u in signs),method)
            if r.success:
                print('ok',signs,method, r.x[-8:].round(3),flush=True);break
        else:print('miss',signs,flush=True)
