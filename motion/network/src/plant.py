"""Local, dimensionless, synthetic two-link rigid arms. No network sockets.
State = (q - Q - V*t, v - V). The leading two indices are seed and arm.
"""
from pathlib import Path
import numpy as np
import json

cfg = json.loads((Path(__file__).resolve().parents[1]/'config.json').read_text())
TH=np.asarray(cfg['theta'])
Q=np.mean(cfg['y0'],axis=0)
V=np.mean(cfg['x0'],axis=0)
G=cfg['g']
N=len(TH)
W=np.array([[3.,0.],[-1.5,1.5*np.sqrt(3)],[-1.5,-1.5*np.sqrt(3)]])
D=len(W)

def model(P,q,v):
    a,b,c,d,e=np.moveaxis(P,-1,0)
    x,y=np.moveaxis(q,-1,0)
    u,w=np.moveaxis(v,-1,0)
    C=c*np.cos(y);S=c*np.sin(y);z=e*G*np.cos(x+y)
    f=z+d*G*np.cos(x)-S*(2*u*w+w*w)
    return a+b+2*C,b+C,b,np.stack([f,z+S*u*u],-1)

def inverse(P,q,v,a):
    i,j,k,f=model(P,q,v)
    u,w=np.moveaxis(a,-1,0)
    return f+np.stack([i*u+j*w,j*u+k*w],-1)

def mul(P,a):
    i,j,k,_=model(P,Q,V)
    u,w=np.moveaxis(a,-1,0)
    return np.stack([i*u+j*w,j*u+k*w],-1)

def rhs(P,t,X,U):
    i,j,k,F=model(P,Q+t*V+X[...,:2],V+X[...,2:])
    a,b=np.moveaxis(U-F,-1,0)
    return np.concatenate([X[...,2:],np.stack([k*a-j*b,i*b-j*a],-1)/(i*k-j*j)[...,None]],-1)

def rows(x,y,t,h):
    """Measured endpoints -> matrix Y such that Y @ theta approximates h*torque."""
    q0=Q+V*t+x[...,:2];q1=Q+V*(t+h)+y[...,:2]
    v0=V+x[...,2:];v1=V+y[...,2:];dv=y[...,2:]-x[...,2:]
    v,w=np.moveaxis(dv,-1,0)
    def bias(q,v):
        q1,q2,u,r=(*np.moveaxis(q,-1,0),*np.moveaxis(v,-1,0))
        return np.stack([-np.sin(q2)*(2*u*r+r*r),np.sin(q2)*u*u,G*np.cos(q1),G*np.cos(q1+q2)],-1)
    z1,z2,z3,z4=np.moveaxis(.5*h*(bias(q0,v0)+bias(q1,v1)),-1,0)
    c=np.cos((q0[...,1]+q1[...,1])*.5)
    return np.stack([np.stack([v,v+w,c*(2*v+w)+z1,z3,z4],-1),
                     np.stack([v*0,v+w,c*v+z2,v*0,z4],-1)],-2)

def solve(data):
    A,B=map(lambda a:np.stack(a,2),zip(*data))
    A=A.reshape(*A.shape[:2],-1,5)
    B=B.reshape(*B.shape[:2],-1,1)
    L,s,R=np.linalg.svd(A,full_matrices=False)
    z=(R.swapaxes(-1,-2)@((L.swapaxes(-1,-2)@B)/np.maximum(s,1.e-25)[...,None]))[...,0]
    return np.clip(z,.95*TH,1.05*TH),z,s[...,-1]

def inputs(seeds,steps,style):
    plants=[]; unit=[]
    for seed in seeds:
        plants.append(TH*(1+np.random.default_rng(seed).uniform(-.05,.05,TH.shape)))
        g=np.random.default_rng(seed+91931)
        shape=(steps+1,N,4)
        if style=='uniform':r=g.uniform(-1.,1.,shape)
        elif style=='corners':r=2*g.integers(2,size=shape)-1.
        elif style=='alternating':r=(2*g.integers(2,size=shape[1:])-1.)*(-1.)**np.arange(shape[0])[:,None,None]
        elif style=='fixed':r=np.broadcast_to(g.uniform(-1.,1.,shape[1:]),shape)
        elif style=='clean':r=np.zeros(shape)
        else:raise ValueError(style)
        unit.append(r)
    return np.asarray(plants),np.asarray(unit)

class Run:
    def __init__(self,seeds,n,eps,nu,style,sub):
        self.eps=eps
        self.nu=nu
        self.sub=sub
        self.P,z=inputs(seeds,n,style)
        self.errors=z*nu
        self.t=0.
        self.X=np.zeros(z[:,0].shape)
        self.obs=self.errors[:,0].copy()
        self.initial_reading=self.obs.copy()
        self.scales=np.array([eps,eps**1.25,eps**(2/3),eps**(2/3)])
        self.peak=np.zeros((len(seeds),4))
        self.history=[];self.work=np.zeros(len(seeds))
        self.Umax=self.work.copy()
        self.counts=np.zeros(N,int)
        self.errors_by_step=[]
    def hold(self,U,h,mask=None):
        if mask is None:mask=np.ones(N,bool)
        U=np.broadcast_to(U,self.P.shape[:2]+(2,)).copy()
        if self.history:assert np.array_equal(U[:,~mask],self.history[-1][1][:,~mask])
        assert np.isfinite(U).all()
        self.counts+=mask
        self.Umax=np.maximum(self.Umax,np.max(abs(U),axis=(1,2)))
        self.work+=h*np.sum(U**2,axis=(1,2))
        old=self.obs
        peak=np.zeros_like(self.peak)
        dt=h/self.sub
        for k in range(self.sub):
            t=self.t+k*dt;X=self.X;P=self.P
            a=rhs(P,t,X,U)
            b=rhs(P,t+dt/2,X+dt*a/2,U)
            c=rhs(P,t+dt/2,X+dt*b/2,U)
            d=rhs(P,t+dt,X+dt*c,U)
            self.X+=dt/6*(a+2*b+2*c+d)
            diff=np.ptp(X,axis=1);ab=np.max(abs(X),axis=1)
            peaks=np.column_stack([diff[:,2:].max(1),diff[:,:2].max(1),ab[:,2:].max(1),ab[:,:2].max(1)])
            peak=np.maximum(peak,peaks/self.scales)
        self.peak=np.maximum(self.peak,peak)
        end=self.X+self.errors[:,len(self.history)+1]
        Y=rows(old,end,self.t,h)
        self.t+=h;self.obs=end
        self.history.append((self.t,U,self.X.copy(),end,peak,mask.copy()))
        return Y,h*U

    def raw(self):
        t,u,x,o,y,m=map(np.asarray,zip(*self.history))
        return dict(times=t,command=u,deviation=x,obs=o,initial_obs=self.errors[:,0],peaks=y,writes=m,plants=self.P)
