"""Structural tests. Run in motion/ with PYTHONPATH=src. No feedback code from held.cpp."""
import itertools as it
import json
from pathlib import Path
import numpy as np, pandas as pd
import sympy as sp
from scipy.integrate import solve_ivp
from second_solver import mechanical,Q,V,P,rhs
from common import W, pilot, LOW, HIGH, durations

def symbolic():
    a,b,c,d,e,x,y,u,w,g=sp.symbols('a b c d e x y u w g')
    L=sp.Matrix([a+b+2*c*sp.cos(y),b+c*sp.cos(y),b,
        -c*sp.sin(y)*(2*u*w+w**2)+g*d*sp.cos(x)+g*e*sp.cos(x+y),
        c*sp.sin(y)*u**2+g*e*sp.cos(x+y)])
    j=sp.factor(L.jacobian([a,b,c,d,e]).det())
    assert sp.simplify(j+g**2*sp.cos(y)*sp.cos(x)*sp.cos(x+y))==0
    assert np.max(abs(np.c_[W,np.ones(4)].T[:2]@np.c_[np.ones(4),np.arange(4)]))<1e-12
    assert np.linalg.matrix_rank(np.c_[W,np.ones(4)])==3
    assert min(LOW[:,0]*LOW[:,1]-HIGH[:,2]**2)>0
    return str(j)

def volume():
    # Enumerate determinants over signed-generator polytopes in d=3.
    # +/- vertices can be identified since only abs(det) is needed.
    def basis(A):
        triples=np.asarray(list(it.combinations(A,3)))
        v=abs(np.linalg.det(triples))
        return triples[v.argmax()].T,v.max()
    rng=np.random.default_rng(99128);worst=[];skew=[]
    for j in range(80):
        P0=np.r_[np.eye(3),rng.standard_normal((6,3))*rng.uniform(.25,6)]
        B,v=basis(P0)
        w=np.linalg.inv(B)
        assert np.max(abs(w@P0.T))<1+1e-12
        for row in w:
            y=row[:2]
            a=y/np.linalg.norm(y) if np.linalg.norm(y)>1.e-15 else np.array([1.,0.])
            D=np.outer(a,row)
            skew.append(abs(D[0,1]-D[1,0]))
            assert np.linalg.norm(P0@D.T,axis=1).max()<=1+1e-12
        z=rng.normal(size=3)*10**rng.uniform(-1,3)
        _,vp=basis(np.vstack([4*P0,z]))
        worst.append(vp/(v*max(4**3,4**2*3*abs(w@z).max())))
    assert max(worst)<1+1e-11 and max(skew)<1e-13
    return {'bodies':len(worst),'max_bound_ratio':max(worst),'max_skew':max(skew)}

def integral():
    # Fix the absolute velocity excursion and shrink the time window.
    # Paired constant impulses cancel to first order even as peak torques grow.
    theta=P[1];alt=theta.copy();alt[0]+=.01
    M,F=mechanical(theta,Q,V)
    out=[]
    for n in (2,8,32):
        for rho in (1.e-2,1.e-3,1.e-4,1.e-5,1.e-6):
            h=rho/n;t=0.;x=np.zeros(4);y=x.copy();i=np.zeros(2)
            mismatch=0.;exc=0.;resid=0.;peak=0.;vmax=0.;aff=0.
            for k in range(n):
                f=F+M@np.array([.45,-.31])*(n*(-1)**k)
                grid=np.linspace(0.,h,9)
                def step(y,p):
                    z=solve_ivp(rhs,(t,t+h),y,method='DOP853',dense_output=True,
                        rtol=1.e-12,atol=1.e-20,args=(f,p))
                    assert z.success
                    return z.sol(t+grid).T
                X,Y=step(x,theta),step(y,alt)
                mismatch=max(mismatch,abs(X-Y).max());exc=max(exc,abs(X[:,2]).max())
                vmax=max(vmax,abs(X[:,2:]).max());peak=max(peak,abs(f).max())
                resid=max(resid,abs(i+grid[:,None]*f-X[:,2:]@M.T-(t+grid[:,None])*F).max())
                aff=max(aff,abs(X[:,2:]-np.linspace(X[0,2:],X[-1,2:],len(grid))).max())
                x=X[-1];y=Y[-1];t+=h;i+=f*h
            out.append(dict(n=n,rho=rho,u_peak=peak,vmax=vmax,mismatch=mismatch,exc=exc,
              ratio=mismatch/(.01*exc),residual=resid,rho2_residual=resid/rho**2,affine=aff))
    df=pd.DataFrame(out);df.to_csv('results/window.csv',index=False)
    assert (df.vmax<=df.rho).all()
    return df.groupby('n')[['u_peak','ratio','rho2_residual']].agg(['min','max']).to_string()

def recheck():
    # Replay every pulse on the first new plant for the staged 10^-9 experiment.
    raw=np.load('results/holdout.npz')
    rid=pd.read_csv('results/holdout.csv').query('scheme=="staged" and noise==1e-9').iloc[0]
    a=lambda k:raw[str(rid['case'])+'_'+k]
    z=a('states');data=a('theta');t=a('times');commands=a('commands').reshape(-1,5,2)
    X=np.zeros_like(z[0]);worst=0.;peak=np.zeros(4);samples=[]
    for i,U in enumerate(commands):
        ts=np.linspace(t[i],t[i+1],101)
        states=[]
        for j in range(5):
            f=solve_ivp(rhs,(t[i],t[i+1]),X[j],method='DOP853',t_eval=ts,
                        rtol=2e-13,atol=2.e-20,args=(U[j],data[j]))
            assert f.success
            states.append(f.y.T)
        path=np.stack(states,axis=1);X=path[-1].copy()
        worst=max(worst,abs(X-z[i+1]).max())
        peak=np.maximum(peak,[np.ptp(path[:,:,2:],axis=1).max(),np.ptp(path[:,:,:2],axis=1).max(),
                               abs(path[:,:,2:]).max(),abs(path[:,:,:2]).max()])
        samples.append(path)
    assert worst<5e-16
    np.savez_compressed('results/replay.npz',samples=np.array(samples),times=t,theta=data,U=commands)
    return {'seed':int(rid.seed),'max_abs_boundary':worst,'vel_peak_ratio':peak[0]/rid.eps,
            'vel_from_RK4':rid.pilot_vel,'min_step':min(np.diff(t))}

def scaling():
    out=[]
    for seed in range(818100,818112):
        theta=P*(1+np.random.default_rng(seed).uniform(-.05,.05,P.shape))
        for eps in (1.e-4,1.e-5,1.e-6,1.e-7,1.e-8,1.e-9):
            for fac in (1.e-3,1.e-2,3.e-2):
                nu=eps*fac;rho=eps**(2/3)
                r,z,_,_=pilot(theta,eps,nu,seed+20000)
                out.append(dict(seed=seed,eps=eps,noise_fraction=fac,rho=rho,norm_error=r['inf_error']*rho/nu,
                   window_ratio=rho**2/nu,**r))
    df=pd.DataFrame(out);df.to_csv('results/scaling.csv',index=False)
    return df.groupby(['noise_fraction','eps']).agg(success=('pilot_ok','sum'),rounds=('rounds','mean'),v=('pilot_vel','max'),
                ratio=('norm_error','median'),worst=('norm_error','max')).to_string()

if __name__=='__main__':
    a={'det':symbolic(),'volume':volume(),'pilot_replay':recheck()}
    print(a,flush=True);print(integral(),flush=True)
    Path('results/checks.json').write_text(json.dumps(a,indent=2))
    print(scaling(),flush=True)
