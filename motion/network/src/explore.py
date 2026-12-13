"""Reconstruct the heuristic search that suggested the certified input.
Only samples inertia vertices and angles. This script never certifies optimality.
"""
from itertools import product
import numpy as np
from scipy.optimize import brentq,minimize_scalar
from plant import TH,Q,V,W,model
from certified import transform

def mat(p):
    i,j,k,_=model(p,Q,V)
    return np.array([[i,j],[j,k]])
o=np.array([0,1,-1,0,0,0])
C=transform([0.]*5)
mats=np.array([[mat(p*(1+.05*np.r_[s,0,0])) for s in product((-1,1),repeat=3)] for p in TH])

def score(root,hand,alpha):
    x=np.cos(alpha);y=np.sin(alpha)
    a=W[[0,1,2] if hand==1 else [0,2,1]]@np.array([[x,y],[-y,x]])
    phi=np.linalg.inv(np.c_[np.cumsum(a,axis=0),np.arange(1.,4.)])[:2]/.12
    K=mats[root]@np.linalg.inv(mat(TH[root]))@phi
    M=(K[None,:,None,:,None,:,None]*mats[:,None,:,None,:,None,:]).reshape(5,8,8,4,6)
    y=C[:3,:4]@M
    z=(o[:4]@M)[...,None,:]
    ratios=np.divide(y,z,out=np.zeros_like(y),where=z!=0)
    vals=abs(y[...,None,:]-ratios[...,None]*z[...,None,:]).sum(-1).min(-1)
    vals[root]*=np.eye(8)[...,None]
    return vals.max((0,1,2))

def weights(t):
    c=(1-t*t)/(1+t*t);s=2*t/(1+t*t)
    a=W@np.array([[c,s],[-s,c]])
    m=mat(TH[3])
    phi=np.linalg.inv(np.c_[np.cumsum(a,0),np.arange(1.,4.)+3*.195/11.805])
    K=[]
    for signs in product((-1.,1.),repeat=5):
        p=TH[3]*(1+.05*np.asarray(signs))
        B=np.linalg.solve(m,np.c_[mat(p),model(p,Q,V)[-1]-model(TH[3],Q,V)[-1]])
        K.append(np.vstack([B,[0,0,1]]).T@phi)
    M=(np.stack(K)[:,None,:,None,:,None]*mats.reshape(40,2,2)[None,:,None,:,None,:]).reshape(32,40,6,6)
    return [minimize_scalar(lambda v:abs((row-v*o)@M).sum(-1).max(),bounds=(-1,1),method='bounded').x for row in C]
def main():
    results=[]
    for hand in (1,-1):
        for root in range(5):
            cost=lambda x:score(root,hand,np.deg2rad(x)).max()
            grid=[cost(i) for i in range(180)]
            points=[minimize_scalar(cost,bounds=(k-1.01,k+1.01),method='bounded') for k in range(180)
                    if grid[k]<=min(grid[k-1],grid[(k+1)%180])]
            best=min(points,key=lambda q:q.fun)
            results.append((best.fun,root,hand,best.x))
            print('root',root+1,'hand',hand,'angle',round(best.x,5),'vertex score',round(best.fun,6),
                  'local minima',','.join(f'{q.fun:.4f}' for q in points))
    _,root,hand,x=min(results)
    t0=np.tan(np.deg2rad((x+90)%180-90)/2)
    def balance(t):
        v=score(root,hand,2*np.arctan(t))
        return v[1]-v[2]
    t=brentq(balance,t0-.0001,t0+.0001,xtol=1e-15)
    print('candidate',root+1,hand,round(float(t),12),'fixed weights',[round(float(v),3 if j<4 else 4) for j,v in enumerate(weights(t))])
if __name__=='__main__':main()
