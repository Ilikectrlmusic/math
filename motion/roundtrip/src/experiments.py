"""Continuous two-link dynamics, actual delayed measurements, held torques.
No network access. Clocks in seconds and torque and velocity in model units.
"""
from pathlib import Path
from itertools import product
import sys,json
import numpy as np
import pandas as pd
from envelope import directed
from teams import star,silent
from budget import critical
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'latency'/'src'))
from joints import dyn
from longer import integrate
EPS=1.e-5
T=.001
N=192
RESET=24
SEED=7416010

def config(L,t,method):
    D=(L-1)/(L+1)
    beta=D/(1-t+t*D)
    if method=='team':
        z=star(L)[-1]
        return silent(L),2*z*L/(L-1)
    if method=='sim':
        row=pd.read_csv('results/fixed_inputs.csv').query('policy==@method and L==@L and t==@t').iloc[0]
        return row.ratio,row.u
    if method in ('mix','blind','wait'):
        branch=directed(D,D,t,full=True)[-1]
        c=branch[{'mix':2,'blind':0,'wait':3}[method]]
        if method!='mix':
            # Conservative near-minimax input obtained from a two-dimensional
            # search in analysis.py. Load only the method-specific pilot.
            row=pd.read_csv('results/fixed_inputs.csv').query('policy==@method and L==@L and t==@t').iloc[0]
            return row.ratio,row.u
        return (1+1/c)/4,2*L*(c-1)/((L-1)*(c+1))
    if method in ('relax','zero'):
        w=(1+t+2*beta)/(t+beta*L)
        C=max(1.,1+t*(1-w))
        if method=='zero':return 1/(2*C),0.
        return (1+1/C)/4,2*L*(C-1)/((L-1)*(C+1))
    return .5,0.

def plant(L,u,method,seed,n=N):
    rng=np.random.default_rng(seed)
    m=5 if method=='team' else 2
    k=rng.uniform(1/L,1,(n,m));xi=rng.uniform(-1,1,(n,m))
    d=rng.uniform(-.3025,-.2975,k.shape);B=rng.uniform(.8,1.2,k.shape)
    beta=rng.uniform(-.002,.002,k.shape)
    # Two orientations, all four conditional corners, and the two
    # first-hold extremes. Remaining draws are IID conditional on the seed.
    w=1. if m==2 else star(L)[2]
    z=u*(1-1/L)/2;p=u*(1+1/L)/2
    k1=1/L+(1-1/L)*w
    a=np.array([p+1-z,p-1-z+2*z*w])
    for rev in [0,1]:
        j=5*rev
        k[j,:2]=[1.,1/L];xi[j,:2]=[-1.,1.]
        for i,v in enumerate(product([1/L,1],[1/L,k1]),j+1):
            k[i,:2]=v;xi[i,:2]=k[i,:2]*u-a
        if rev:
            for Q in (k,xi):Q[j:j+5,:2]=Q[j:j+5,:2][:,::-1].copy()
    assert np.max(abs(xi))<1+1e-12
    xi=xi.clip(-1,1)
    if m==5:
        k[:10,2:4]=k[:10,:2][:,::-1];xi[:10,2:4]=xi[:10,:2][:,::-1]
    P=np.stack([1/k+d*d/B,1/B,-d/B,xi/k-d*beta/B,beta/B],axis=-1)
    q=rng.uniform(-1,1,(22,n,m,2))
    q[:,:10]=np.sign(q[:,:10])
    return P,q

def run(L=3.35,t=.59,method='relax',K=7.,scale=.99995,noise=1e-16,
        gamma=1.e-5,sub=6,seed=SEED,forced=None,guard=0):
    ratio,u=config(L,t,method)
    h=EPS*(ratio if forced is None else forced)*scale
    P,E=plant(L,u,method,seed)
    n,m=P.shape[:2]
    now=0.;X=np.zeros((n,m,4));trace=[];peak=np.zeros((n,2));work=np.zeros(n)
    Z=np.zeros_like(X[...,:2])
    limit=np.zeros(n);clips=np.zeros(n,dtype=int)
    def advance(time,U):
        nonlocal now,peak,X,work,limit,clips
        dt=(time-now)/sub
        assert dt>0
        amplitude=np.sum(abs(U),axis=-1)
        clips+=(amplitude.max(1)>K+1.e-12)
        U=U/np.maximum(1.,amplitude[...,None]/K)
        limit=np.maximum(limit,np.sum(abs(U),axis=-1).max(1))
        work+=np.sum(U*U,(1,2))*(time-now)
        for _ in range(sub):
            k1=dyn(X,P,U,1.)
            k2=dyn(X+dt*k1/2,P,U,1.)
            k3=dyn(X+dt*k2/2,P,U,1.)
            k4=dyn(X+dt*k3,P,U,1.)
            X=X+(k1+2*k2+2*k3+k4)*(dt/6)
            peak=np.maximum(peak,np.ptp(X[...,2:],axis=1)/EPS)
        now=time
        Y=X[...,2:]+noise*E[len(trace)]
        trace.append((time,U.copy(),X.copy(),Y,peak.copy()))
        return Y

    U=Z.copy();U[...,0]=u
    D=(L-1)/(L+1);M=(1+1/L)/2
    obs=advance(.25*h,U)[...,0]
    s=(obs/(.25*h)).clip(u/L-1,u+1)
    width=4*noise/h if guard&1 else 0.
    lo=((s-1-width)/u).clip(1/L,1) if u>1e-12 else np.full_like(s,1/L)
    hi=((s+1+width)/u).clip(1/L,1) if u>1e-12 else np.ones_like(s)
    mid=(lo+hi)/2;rad=(hi-lo)/(hi+lo)
    at1=advance(h,U)[...,0]
    floor=max(2.e-5,3*np.sqrt(noise/h)) if guard&2 else 2.e-5
    kick=lambda w:np.copysign(np.maximum(abs(w),floor),w)
    q=np.arange(n);j=rad.argmin(1);A=(q,j);B=(q,1-j)
    if method=='team':
        z=star(L)[-1]
        center=2*z/D+2*(1-z)-(1+z)/D
        delta=kick((center-2*s)/mid)
        U[...,0]=u+delta
        Y=advance(2*h,U)
        kh=(((Y[...,0]-at1)/h-s)/delta).clip(1/L,1)
        wait=np.zeros(n,bool)
        btime=2.
    else:
        # All messages are delivered at the upper delay. The first packet
        # in each direction leaves at h/4. A sends a new secant at (1+g)h.
        p=t+gamma
        assert t+.25<=1 and .5<p<.75 and p+gamma<1
        a=rad[A];b=rad[B];d=s[A]-s[B]
        diff=np.where(abs(d)>1.e-10,d,1.e-10)
        capdose=K/(2*L)
        if method=='sim':
            da=-2*d/mid[A]
        elif method in ('mix','blind','wait'):
            _,coef,lft,rgt,index,values=directed(a,b,p,full=True)
            if method!='mix':
                C=values[0 if method=='blind' else 3]
                x,pinv=(1.,p+(1-p)/np.maximum(b,1.e-12)) if method=='blind' else (2*p,1/np.maximum(b,1.e-12))
                coef=np.maximum(0.,np.maximum(1+(1-C)/p,1+(1-C*pinv)/x))/(1-a)
            parallel=(a<=.5)
            if method!='mix':parallel |= (C>2*a)
            da=-d*np.where(parallel,2.,coef)/mid[A]
        elif method in ('zero','relax'):
            beta=D/(1-t+t*D)
            omega=(1+t+2*beta)/(t+beta*L)
            f=np.minimum(1.,omega+.5*(D-a)) if method=='relax' else omega
            da=-d*f/lo[A]
        else:da=-L*d
        da=kick(da)
        U[...,0][A]=u+da
        V=advance((1+gamma)*h,U)[...,0]
        report=(V-at1)[A]/(gamma*h)
        w=((s[A]-report)/diff).clip(-10,10)
        if method=='sim':
            # Local observations of the new slopes are unused in the
            # inter-arm decisions. No post-change message is necessary.
            wait=np.zeros(n,bool)
            db=np.zeros(n)
            early=s[B].copy()
        elif method in ('mix','blind','wait'):
            blind=np.abs(2-w)*b/(1-p+p*b)
            waiting=np.abs(1+2*p*(1-w))*b
            wait=(waiting<blind) if method=='mix' else np.full(n,method=='wait')
            wait &= ~parallel
            y=np.where(wait,(1+2*p*(1-w))/p,(2-w)/(1-p+p*b))
            y=np.where(parallel,0.,y)
            db=d*y/mid[B]
            early=s[B]+(1-b)*y*d
        elif method in ('zero','relax','early'):
            wait=np.zeros(n,bool)
            y=(2-w)/(1-p+p*D)
            db=d*y/M
            early=s[B]+(1-D)*d*y
        else:
            wait=w>3
            mu=np.maximum(0.,(2*t*(w-1)-2)/t)
            db=np.where(wait,-d*L*mu,0.)
            early=s[B].copy()
        db=kick(db)
        atB=advance((1+p)*h,U)[...,0]
        U[...,0][B]=u+db
        V=advance((1+p+gamma)*h,U)[...,0]
        answer=(V-atB)[B]/(gamma*h)
        # B's response cannot reach A by 2h. Only early is used here.
        at2=advance(2*h,U)[...,0]
        kh=np.zeros_like(s)
        applied_a=trace[-1][1][...,0][A]-u
        kh[A]=(((at2-at1)[A]/h-s[A])/applied_a).clip(1/L,1)
        U[...,0][A]=np.where(wait,u+da,u+(early-s[A])/kh[A])
        # Return arrives at (1+2p)h. The waiting controller can act now.
        advance((1+2*p)*h,U)
        late=answer
        if method=='peak':
            demand=(s[A]-answer)/diff
            late=s[A]-d*np.minimum(demand,capdose*w)
        U[...,0][A]=np.where(wait,u+(late-s[A])/kh[A],U[...,0][A])
        V=advance((2+p)*h,U)[...,0]
        applied_b=trace[-1][1][...,0][B]-u
        kh[B]=(((V-atB)[B]/h-s[B])/applied_b).clip(1/L,1)
        # For the wait route B keeps its command unless A's cap binds.
        adjust=(~wait)|((method=='peak')&wait)
        U[...,0][B]=np.where(adjust,u+(np.where(wait,late,early)-s[B])/kh[B],u+db)
        Y=advance(4*h,U)
        btime=4.
    startup=peak.copy()
    U[...,0]=u-(s+Y[...,0]/(RESET*h))/kh
    Y=advance((btime+RESET)*h,U)
    ph=peak.copy()
    center=Z.copy();center[...,0]=u-s/kh
    tri=np.array([[1.,0.],[0.,1.],[-1.,-1.]])
    for g,(dt,mag) in enumerate([(h,.03),(10*h,.20),((T-(btime+RESET+33)*h)/3,.3)]):
        assert dt>h-1e-14
        origin=Y;vel=[];forces=[]
        for vec in tri:
            if g==0:force=center+mag*vec
            else:
                target=mag*vec-origin/(3*dt)
                force=fit[...,2]+(fit[...,:2]@target[...,None])[...,0]
            v=advance(now+dt,force)
            vel.append((v-Y)/dt);forces.append(trace[-1][1]);Y=v
        mat=np.stack(vel,axis=2)
        mat=np.concatenate([mat,np.ones_like(mat[...,:1])],axis=-1)
        fit=np.linalg.solve(mat,np.stack(forces,axis=2)).swapaxes(-1,-2)
    times,forces,states,obs,peaks=map(np.array,zip(*trace))
    last=np.zeros_like(s)
    for i in range(1,len(times)):
        changed=np.any(forces[i]!=forces[i-1],axis=2)
        assert np.all(times[i-1]-last[changed]>=h-1.e-14)
        last[changed]=times[i-1]
    assert np.all(times[-1]-last>=h-1.e-14) and abs(times[-1]-T)<1.e-14
    corr,plain=integrate(times,obs,forces,1.,at=range(len(times)-3,len(times)))
    risk=np.max(abs(corr-P),(1,2))*T/noise
    absolute=np.max(abs(states[...,2:]),(0,2,3))/T
    df=pd.DataFrame(dict(index=q,corner=q<10,peak=peak.max(1),axis1=startup[:,0],axis2=startup[:,1],
          reset=ph.max(1),absolute=absolute,torque=limit,effort=work,clips=clips,
          ok=(peak.max(1)<=1)&(absolute<=1),wait=wait,risk=risk,h=h,u=u,ratio=ratio))
    tape=dict(P=P,time=times,force=forces,state=states,obs=obs,peaks=peaks,leader=j,wait=wait,
              estimate=corr,noise=noise*E[:len(trace)])
    return df,tape
