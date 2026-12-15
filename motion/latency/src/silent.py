"""Ten local writes. All quantities carry seed, arm as the first two axes.
No controller or estimator can read the simulation's P or X.
"""
from pathlib import Path
from itertools import product
import sys,json
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'network'/'src'))
from plant import Q,V,TH,G,N,Run,model,inverse,solve,rows,W,cfg as original
cfg=json.loads(Path('config.json').read_text())
for key in ('theta','x0','y0','eps','nu','g','window'):assert cfg[key]==original[key]
eps=cfg['eps'];nu=cfg['nu'];rho=1.e-4
S=np.array([[1,1],[1,-1],[-1,0]])
E=np.array([[1,1],[-1,-1],[1,-1],[-1,1]])
def maps(weights=(.30,-.40,.82)):
    x,y=Q;u,w=V;Y=np.cos(y);X=G*np.cos(x);Z=G*np.cos(x+y)
    d=-np.sin(y)*(2*u*w+w*w);e=np.sin(y)*u*u
    P=np.array([[1,1,2*Y,0,0],[0,1,Y,0,0],[0,1,Y,0,0],[0,1,0,0,0],
                [0,0,d,X,Z],[0,0,e,0,Z]])
    skew=np.eye(6)[1]-np.eye(6)[2]
    a,b,c=np.array([[1,-1,-1,1,0,0],[0,0,0,1,0,0],[0,1/Y,0,-1/Y,0,0]])-np.outer(weights,skew)
    C=np.stack([a,b,c,(np.eye(6)[4]-np.eye(6)[5]+(e-d)*c)/X,(np.eye(6)[5]-e*c)/Z])
    assert np.max(abs(C@P-np.eye(5)))<1.e-14
    return P,C

def base(x,t):
    return np.concatenate([x[...,j,None,None]*np.eye(2) for j in range(2)]+[
                    np.broadcast_to(t*np.eye(2),x.shape+(2,))],axis=-1)
def estimate(z,weights=(.30,-.40,.82)):
    P,C=maps(weights)
    prev=z['initial_obs'];A=0.;b=0.;D=[];t=0.
    for s,U,o in zip(z['times'],z['command'],z['obs']):
        h=s-t
        A=A+rows(prev,o,t,h)
        b=b+U*h
        t=s;prev=o
        V0=base(o[...,2:],s)
        D.append((V0+(A-V0@P)@C,b,A))
    def reduce(data):
        x,y,u,v=data[-4:];s,t,g,j=z['times'][-4:]
        return np.concatenate([(t*x-s*y)/(s+t),(j*u-g*v)/(g+j),(u+v)/2],axis=2)
    A,b=map(reduce,list(zip(*D))[:2])
    raw6=np.linalg.solve(A/rho,b[...,None]/rho)[...,0]
    direct=raw6@C.T
    return direct,A,b,D


def run(seeds,style='uniform',sub=8,amplitude=99.5,second=10.,times=None,one_stage=False,revised=False):
    if times is None:times=cfg['revised' if revised else 'times']
    tri,quad=(-S,E[[0,1,3,2]]) if revised else (S,E)
    sim=Run(seeds,10,eps,nu,'clean' if style=='signs' else style,sub)
    if style in ('corners','alternating'):
        code=(np.arange(len(seeds))[:,None]*np.array([3,5,7,11,13])+np.arange(N))%32
        sim.P=TH*(1+.05*(2*((code[...,None]>>np.arange(5))&1)-1))
    if style=='signs':
        sim.P[:]=TH;sim.P[:,1,0]=2.5617
        sim.errors[:,7:,1,2:]=nu*np.array(list(product((-1.,1.),repeat=8))).reshape(-1,4,2)
    sim.errors[:,0]=0.;sim.obs.fill(0.);sim.initial_reading.fill(0.)
    def targets(d,t):return np.column_stack([d,t])*eps
    ini=targets(tri,times[:3])
    M0=np.stack(model(TH,Q,V)[:3],axis=-1)[...,[0,1,1,2]].reshape(N,2,2)
    F0=model(TH,Q,V)[3]
    rate=np.concatenate([M0,F0[:,None,:]],axis=1)
    rate=np.broadcast_to(rate,(len(seeds),)+rate.shape)
    impulse=0.
    for stage,Z in enumerate([ini,targets(second*tri,times[3:6]),targets(amplitude*quad,times[6:])]):
        if stage==2 and one_stage:rate=first_rate
        P=Z@rate
        meas=[]
        for j,(_,_,t) in enumerate(Z):
            h=t-sim.t
            U=(P[...,j,:]-impulse)/h
            sim.hold(U,h)
            impulse=P[...,j,:]
            meas.append(np.concatenate([sim.obs[...,2:],np.full_like(sim.obs[...,:1],t)],axis=-1))
        if stage<2:
            rate=np.linalg.solve(np.stack(meas,axis=2),P)
            if stage==0:first_rate=rate
    z=sim.raw()
    raw,A,b,D=estimate(z)
    naive=estimate(z,(0,0,0))[0]
    ls=solve([(a/rho,u/rho) for _,u,a in D[-4:]])[1]
    clip=lambda p:np.clip(p,.95*TH,1.05*TH)
    err=lambda p:np.max(abs(p-sim.P),axis=(1,2))*rho/nu
    z.update(seeds=np.array(seeds),estimate=clip(raw),unclipped=raw,uncorrected=naive,least_squares=ls,
             reduced_A=A,reduced_b=b)
    assert sim.counts.sum()==50 and abs(sim.t-36.e-6)<1e-18
    df=pd.DataFrame(dict(seed=seeds,style=style,writes=sim.counts.sum(),attempts=0,
        v=sim.peak[:,0],p=sim.peak[:,1],vabs=sim.peak[:,2],pabs=sim.peak[:,3],
        risk=err(clip(raw)),unclipped=err(raw),ls=err(clip(ls)),uncorrected=err(clip(naive)),
        torque=sim.Umax,effort=sim.work))
    return df,z
