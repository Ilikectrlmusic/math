"""Independent LP over held forces per class and finite-noise trajectories."""
import numpy as np
import pandas as pd
from scipy.optimize import linprog, minimize_scalar
from scipy.sparse import diags,hstack,vstack,csr_matrix
from pathlib import Path
from itertools import product
import sympy as sp

def optimal(L):
    D=(L-1)/(L+1)
    ratio=.5 if L<=3 else (3*L-1)/(8*(L-1)) if L<=5 else .5-.25*(1-1/np.sqrt(L-1))**2
    z=.5/ratio-1
    l=1/L
    u=2*z/(1-l) if L>1 else 0.
    gamma=0. if L<=3 else 2*(1-z)-(1+z)/D
    return ratio,u,u*(1+l)+gamma
def lp(L,u,n=41):
    # Real accelerations reachable at the initial held force. Include the
    # changes of the limiting mass interval but no analytic maximizing pair.
    l=1/L
    y=np.unique(np.concatenate([np.linspace(l*u-1,u+1,n),
                    np.linspace(l*u-1,u-1,n),np.linspace(l*u+1,u+1,n)]))
    if u<1.e-13:lo=np.full(len(y),l);hi=np.ones(len(y))
    else:lo=np.maximum(l,(y-1)/u);hi=np.minimum(1.,(y+1)/u)
    lo=np.minimum(lo,1.);hi=np.maximum(hi,l)
    # unknown vector [radius, center, impulse increments for each slope]
    a=[];b=[]
    for k,sign in product((lo,hi),[1,-1]):
        p=csr_matrix(np.tile([-1,-sign],(len(y),1)))
        a.append(hstack((p,diags(sign*k))))
        b.extend(-2*sign*y)
    obj=np.zeros(len(y)+2);obj[0]=1
    out=linprog(obj,A_ub=vstack(a),b_ub=b,bounds=[(None,None)]*len(obj),method='highs')
    assert out.success
    return max(out.fun,(y[-1]-y[0])/2)
def analytic():
    D=sp.symbols('D',positive=True)
    xi=(sp.sqrt(2*D)-sp.sqrt(1-D))**2
    T=sp.sqrt(2*D)-sp.sqrt(1-D)
    assert sp.simplify(1+D+xi+2*sp.sqrt(1-D)*T-4*D)==0
    L=sp.symbols('L',positive=True)
    E=(L-1)/(L+1)
    assert sp.simplify((1-(2*E-1)/(4*E))/2-(3*L-1)/(8*(L-1)))==0
    assert sp.simplify((1-(2*(sp.sqrt(L-1)-1)**2/(L+1))/(4*E))/2-
                (sp.Rational(1,2)-(1-1/sp.sqrt(L-1))**2/4))==0
    s=[]
    for L in [1.,2.,2.99,3.,3.01,4.,4.99,5.,5.01,6.,8.,10.,20.,100.]:
        exact,u,v=optimal(L)
        if L==1:opt=0.
        else:
            res=minimize_scalar(lambda x:lp(L,x),bounds=(0,2/(1-1/L)),
                    method='bounded',options=dict(xatol=1e-8))
            assert res.success
            opt=res.x
        numeric=.5/lp(L,opt,401)
        if numeric<=.5/lp(L,0.,401):opt=0.;numeric=.5/lp(L,0.,401)
        assert abs(numeric-exact)<1.e-4
        s.append([L,u,v,exact,opt,numeric,abs(numeric-exact),.5/lp(L,0.)])
    df=pd.DataFrame(s,columns=['L','u','center','exact','mesh_u','mesh','err','zero'])
    df.to_csv('results/phase.csv',index=False)
    print(df.to_string(index=False),flush=True)
def experiment():
    eps=1.e-5;nu=1.e-11;zeta=.002
    records=[];archive={}
    for L in [2,3,4,5,6,10,20,100]:
        r,u,target=optimal(L)
        l=1/L
        gen=np.random.default_rng(4091000+L)
        K=gen.uniform(l,1.,size=(256,5))
        b=gen.uniform(-1,1,size=K.shape)
        # Deterministic pairs realizing the initial full span.
        K[0,:2]=[1.,l];b[0,:2]=[-1,1]
        # Include the endpoints of both critical conditional gain intervals.
        D=(L-1)/(L+1);z=u*(1-l)/2
        Bstar=1. if L<=5 else 1/(np.sqrt(L-1)-1)
        p=u*(1+l)/2
        k0=l+(1-l)*Bstar
        for idx,(y,k) in enumerate(product([1-z],[l,1])):
            for j,kk in enumerate([l,k0]):
                m=1+idx*2+j
                K[m,:2]=[k,kk]
                b[m,:2]=[k*u-(p+y),kk*u-(p-(1+z-2*z*Bstar))]
        assert np.max(abs(b))<=1+1.e-12
        b=b.clip(-1.,1.)
        err=gen.uniform(-nu,nu,size=(3,256,5))
        for tag,c,u1,center in [('optimal',.995*r,u,target),('above',1.005*r,u,target),
                ('zero',.995*r,0.,0.),('extend_first',.499,0.,0.)]:
            h=eps*c
            v1=h*(K*u1-b)
            y=(v1+err[0])/h
            obs=y.clip(l*u1-1,u1+1)
            kl=np.maximum(l,(obs-1)/u1) if u1 else l
            ku=np.minimum(1.,(obs+1)/u1) if u1 else 1.
            w0=2*(center-2*obs)/(kl+ku)
            w=np.where(w0>=0,np.maximum(w0,zeta),np.minimum(w0,-zeta))
            v2=v1+h*(K*(u1+w)-b)
            kh=(((v2+err[1]-v1-err[0])/h-y)/w).clip(l,1.)
            bh=(kh*u1-y).clip(-1.,1.)
            u3=(bh-(v2+err[1])/h)/kh
            v3=v2+h*(K*u3-b)
            peak=np.stack([np.ptp(v,axis=1)/eps for v in (v1,v2,v3)],1)
            margin=peak.max(1)
            if tag=='optimal':assert np.max(margin)<1
            if tag=='above':assert np.max(margin)>1
            key='m%d_'%L+tag
            archive[key]=np.stack([K,b,*err,v1,v2,v3,kh,bh,w,u3])
            records.append([L,tag,c,*peak.max(0),int(sum(margin>1))])
    d=pd.DataFrame(records,columns=['L','policy','hold','first','second','reset','violations'])
    d.to_csv('results/phase_cases.csv',index=False)
    np.savez_compressed('results/phase_raw.npz',**archive)
    print(d[d.L.isin([4,10,100])].to_string(index=False))
if __name__=='__main__':analytic();experiment()
