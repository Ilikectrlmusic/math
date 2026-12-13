"""Common excitation subject to relative velocity and absolute task constraints.
No access to true parameters except in synthetic state propagation and scoring.
"""
import numpy as np
from probes import mech, rhs
from prices import th, Q, V, c

W = 3*np.array([[1,-1,-1,1],np.array([1,-3,3,-1])/np.sqrt(5.)]).T
LOW, HIGH = .95*th, 1.05*th

def durations(eps, noise, ratio_scale=.25):
    # Choose equal geometric ratios ending exactly at .205 rho.
    a,b=.07*eps,.205*eps**(2/3)
    growth=max(1.5,ratio_scale*np.sqrt(eps/noise)) if noise>0 else np.inf
    stages=max(1,int(np.ceil(np.log(b/a)/np.log(growth))))
    return np.geomspace(a,b,stages+1)

def matrix(P,q,v):
    a,b,d,f=mech(P,q,v)
    return np.stack([np.column_stack([a,b]),np.column_stack([b,d])],axis=1),f

def plan(theta,q0,v0,h):
    M,F=matrix(theta,q0,v0)
    acc=W[:,None,:]+(V-v0)/(4*h)
    return F+np.einsum('iab,jib->jia',M,acc)

def design(q,v,h):
    """Each column is tau for a unit parameter, computed from boundary readings.
    M at the endpoint-average angle times secant acceleration, plus trapezoidal F.
    """
    y=[]
    for z in np.eye(5):
        P=np.tile(z,(4*len(th),1))
        M,_=matrix(P,((q[:-1]+q[1:])*.5).reshape(-1,2),v[:-1].reshape(-1,2))
        F=mech(np.tile(z,(5*len(th),1)),q.reshape(-1,2),v.reshape(-1,2))[-1].reshape(v.shape)
        u=(M@(np.diff(v,axis=0)/h).reshape(-1,2,1)).reshape(4,len(th),2)+.5*(F[:-1]+F[1:])
        y.append(u.transpose(1,0,2).reshape(len(th),8))
    return np.stack(y,axis=-1)

def estimate(q,v,U,h,clip=True):
    Y=design(q,v,h)
    B=U.transpose(1,0,2).reshape(len(th),8)
    z=np.array([np.linalg.lstsq(y,b,rcond=None)[0] for y,b in zip(Y,B)])
    s=np.linalg.svd(Y,compute_uv=False)[:,-1]
    return (np.clip(z,LOW,HIGH) if clip else z),z,s

def sense(t,x):
    return x+np.r_[Q+V*t,V]

def noise_records(n,seed,style='uniform'):
    rg=np.random.default_rng(seed)
    sh=(4*n+1,len(th),4)
    if style=='uniform':return rg.uniform(-1.,1.,sh)
    if style=='corner':return 2*rg.integers(2,size=sh)-1.
    if style=='fixed':return np.repeat(rg.uniform(-1.,1.,(1,*sh[1:])),sh[0],axis=0)
    if style=='alternate':return (-1.)**np.arange(sh[0])[:,None,None]*(2*rg.integers(2,size=sh[1:])-1.)
    raise ValueError(style)

def pilot(P,eps,noise,seed,style='uniform',qratio=1.,scheme='staged',sub=8):
    ds=durations(eps,noise)
    if scheme=='short':ds=ds[:1]
    if scheme=='long':ds=ds[-1:]
    N=len(th)
    Wn=noise_records(len(ds),seed,style)*noise
    Wn[:,:,:2]*=qratio
    t=0.;x=np.zeros((N,4));peak=np.zeros(4);Upeak=0.;work=0.
    west=th.copy()
    st=[x.copy()]; obs=[sense(t,x)+Wn[0]];ts=[0.]
    Us=[];diag=[];fit=[]
    for k,h in enumerate(ds):
        U=plan(west,obs[-1][:,:2],obs[-1][:,2:],h)
        Upeak=max(Upeak,abs(U).max())
        work+=np.sum(U**2)*h
        for u in U:
            z=h/sub
            for _ in range(sub):
                k1=rhs(P,t,x,u)
                k2=rhs(P,t+z/2,x+z*k1/2,u)
                k3=rhs(P,t+z/2,x+z*k2/2,u)
                k4=rhs(P,t+z,x+z*k3,u)
                x+=z/6*(k1+2*k2+2*k3+k4)
                t+=z
                peak=np.maximum(peak,[np.ptp(x[:,2:],axis=0).max(),np.ptp(x[:,:2],axis=0).max(),abs(x[:,2:]).max(),abs(x[:,:2]).max()])
            st.append(x.copy());ts.append(t)
            obs.append(sense(t,x)+Wn[len(obs)])
        block=np.array(obs[-5:])
        est,raw,s=estimate(block[:,:,:2],block[:,:,2:],U,h)
        if scheme!='frozen' or k==len(ds)-1:west=est
        diag.append([h,np.max(abs(est/P-1)),np.max(abs(raw/P-1)),np.min(s),np.max(abs(est-P)),*peak])
        Us.append(U);fit.append(raw)
    record=dict(steps=ds,states=st,times=ts,obs=obs,commands=Us,raw=fit,theta=P,diagnostics=diag)
    row=dict(pilot_count=N*4*len(ds),rounds=4*len(ds),pilot_min=min(ds),pilot_duration=t,excitation=abs(W).max(),
        ident_error=np.max(abs(west/P-1)),raw_error=diag[-1][2],inf_error=diag[-1][4],smin=min(d[3] for d in diag),
        pilot_vel=peak[0]/eps,pilot_pos=peak[1]/eps**1.25,pilot_vtask=peak[2]/eps**(2/3),pilot_qtask=peak[3]/eps**(2/3),
        pilot_u=Upeak,pilot_u2=work)
    row['pilot_ok']=max(row['pilot_'+k] for k in ['vel','pos','vtask','qtask'])<=1.
    return row,record,west,x

