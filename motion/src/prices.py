"""Spectra of nominal inverse-dynamics derivatives and simultaneous cost bounds."""
import itertools as it
import numpy as np
from scipy.optimize import linprog
from scipy.integrate import simpson
from itertools import combinations as pairs
from pathlib import Path
import json
c=json.loads(Path("config.json").read_text())
th=np.array(c["theta"]); Q=np.mean(c["y0"],0); V=np.mean(c['x0'],0); T=c['T']
def nominal(t):
    q=Q+np.asarray(t)[...,None]*V
    v,w=V
    A,B,C,D,E=th.T
    g=c["g"]
    x,y=q[...,0,None],q[...,1,None]
    J=B+C*np.cos(y)
    I=A+B+2*C*np.cos(y)
    z=-g*E*np.sin(x+y)*(v+w)
    tx=z-g*D*np.sin(x)*v-C*np.cos(y)*w*(2*v*w+w*w)
    ty=z+C*np.cos(y)*w*v*v
    return np.stack((B*tx-J*ty,I*ty-J*tx),-1)/(I*B-J*J)[...,None]
def imax(a):return np.max(np.abs(a),axis=-1)
def edges(n):
    ij=list(pairs(range(n),2))
    return np.asarray(ij),np.array([np.eye(n)[i]+np.eye(n)[j] for i,j in ij])
def measures(A):
    ij,H=edges(A.shape[1])
    a=imax(A[:,ij[:,0]]-A[:,ij[:,1]])
    return np.sqrt(a/12),H
def dual(n=5):
    # Extreme points of {d>=0:H^T d<=1} on a complete graph, by active constraints.
    ij,H=edges(n)
    m=len(H);out=[np.zeros(m)]
    for k in range(1,n+1):
        for row in pairs(range(n),k):
            for col in pairs(range(m),k):
                a=H[list(col)][:,list(row)].T
                if abs(np.linalg.det(a))<1.e-6:continue
                x=np.linalg.solve(a,np.ones(k))
                if min(x)<=0:continue
                d=np.zeros(m);d[list(col)]=x
                if np.max(H.T@d)<=1+1e-10:
                    out.append(d)
    z=np.unique(np.array(out),axis=0)
    assert (z@H<=1+1e-10).all()
    return z
def cover(a):
    d,H=measures(a)
    r=np.array([linprog(np.ones(H.shape[1]),A_ub=-H,b_ub=-w,method='highs').x for w in d])
    assert (r@H.T+1e-8>=d).all()
    lo=(a-24*r[...,None]**2).max(axis=1)
    hi=(a+24*r[...,None]**2).min(axis=1)
    assert np.max(lo-hi)<1e-6
    b=(lo+hi)/2
    cost=np.sqrt(imax(a-b[:,None,:])/6)
    assert (cost<=2*r+1e-6).all()
    return r,b
def represent(a,b):return np.sqrt(imax(a-b[:,None,:])/6).sum(axis=1)
def main():
    T=c['T'];D=dual();print('dual vertex count',len(D))
    path=Path('results')
    for N in [256,1024,4096,16384]:
        t=np.linspace(0,T,N+1)
        a=nominal(t);d,H=measures(a);L=(d@D.T).max(axis=1)
        S=d.max(axis=1)
        trial={k:represent(a,a[:,k,:]) for k in range(5)}
        candidate=np.min(list(trial.values()),axis=0)
        ref=represent(a,np.zeros((len(t),2)))
        pair=measures(a[:,[0,3]])[0].ravel()
        report={j:float(simpson(v,x=t)) for j,v in dict(pair=pair,sync=S,lp=L,pivot=candidate,zero=ref).items()}
        print(N,report,flush=True)
    grid=np.linspace(0,T,561)
    A=nominal(grid)
    r,b=cover(A)
    d,H=measures(A)
    assert np.allclose(r.sum(axis=1),(d@D.T).max(axis=1))
    print('LP centre vs LP (integrated coarse comparison)',simpson(represent(A,b),x=grid),simpson(r.sum(axis=1),x=grid))
    # Compare five arm-centres and the LP centre. Interpolation produces a continuous table.
    opts=np.concatenate([A,b[:,None,:]],axis=1)
    score=np.array([represent(A,opt) for opt in opts.transpose(1,0,2)])
    idx=score.argmin(axis=0)
    bsel=opts[np.arange(len(A)),idx]
    bsel[[0,-1]]=0
    # Only used to define the numerical policy, not needed to infer a pointwise optimal centre.
    bfull=np.column_stack([np.interp(t,grid,v) for v in bsel.T])
    report['table']=float(simpson(represent(a,bfull),x=t))
    print('interpolated choice',report['table'])
    np.savetxt(path/'centre.csv',np.column_stack([grid,bsel,r,idx]),delimiter=',',header='t,b1,b2,r1,r2,r3,r4,r5,choice',comments='')
    np.savez_compressed(path/'costs.npz',t=t,A=a,lp=L,sync=S,pair=pair,zero=ref,table=represent(a,bfull),dual=D)
    (path/'costs.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()
