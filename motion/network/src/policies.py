"""Decentralized identification policies and sample bookkeeping.
The plant receives the applied forces. The policies read only observation arrays.
"""
from plant import (Q,V,W,D,N,TH,Run,solve,inverse,mul,np)
import pandas as pd

def steps(eps,nu,kappa=.08,last=.115,rate=.018,levels=None,window=None):
    a=kappa*eps; b=last*eps**(2/3)
    G=max(1.6,rate*eps/nu)
    if levels is None:levels=max(1,int(np.ceil(np.log(b/a)/np.log(G))))
    if window is not None:
        from scipy.optimize import brentq
        duration=window*eps**(2/3)/D
        if duration<=a*(levels+1):raise ValueError('horizon too small')
        R=brentq(lambda u:a*sum(u**i for i in range(levels+1))-duration,1.,max(2.,duration/a),xtol=1e-14)
        return a*R**np.arange(levels+1)
    return np.geomspace(a,b,levels+1)

def initial(sim,h):
    data=[]
    for w in W:
        U=inverse(TH,Q,V,w)
        y,f=sim.hold(U,h)
        data.append((y/h,f/h))
    return solve(data)[0]

def silent(sim,hs,est,pooled=False):
    # Simultaneously follow d fixed directions, without inter-arm data.
    past=[]
    for h in hs[1:]:
        data=[]
        shift=sim.obs[...,2:]/(D*h)
        for w in W:
            U=inverse(est,Q,V,w-shift)
            y,f=sim.hold(U,h)
            data.append((y/h,f/h))
        past.extend([(a*h,b*h) for a,b in data])
        if pooled:est,raw,s=solve([(a/h,b/h) for a,b in past])
        else:est,raw,s=solve(data)
    return est,raw,s

def relay(sim,hs,est,root,mode,delivery=None):
    # One unchanged input on each long leg. The first extends the last pilot input.
    follower=np.arange(N)!=root
    data=[];frames=[]
    pilots=np.array([o[:,root:root+1,2:] for _,_,_,o,_,_ in sim.history])
    inc=np.diff(np.concatenate([sim.initial_reading[None,:,root:root+1,2:],pilots]),axis=0)/hs[0]
    for leg,j in enumerate([2,0,1]):
        leader_torque=inverse(TH[root],Q,V,W[j])
        ysum=0.;fsum=0.; prev=None
        for k,h in enumerate(hs[1:]):
            # The payload includes a velocity sample in deviation coordinates and
            # the observed pilot slope for this leg. One frame, independent of N.
            payload=np.concatenate([sim.obs[:,root:root+1,2:],inc[j]],axis=-1)
            frames.append(payload[:,0])
            if delivery is not None:
                frame=delivery(len(frames)-1,root,payload)
            else:frame=payload
            head=frame[...,:2]
            y=sim.obs[...,2:]-head
            if not k:
                slope=frame[...,2:]
                U=inverse(est,Q,V,slope-y/h)
            else:
                err=(y-prev)/hs[k]
                if mode=='no_feedback':err=err*0.
                if mode=='no_reset':reset=0.
                else:reset=y/h
                U=U-mul(est,err+reset)
            prev=y
            U[:,root]=leader_torque
            mask=(np.ones(N,bool) if k==0 and leg>0 else follower)
            Y,F=sim.hold(U,h,mask)
            ysum=ysum+Y;fsum=fsum+F
        data.append((ysum/sum(hs[1:]),fsum/sum(hs[1:])))
    sim.frames=np.array(frames)
    return solve(data)

def run(seeds,eps,nu,root,style='uniform',sub=8,mode='policy',delivery=None,**kw):
    hs=steps(eps,nu,**kw)
    L=len(hs)-1
    sim=Run(seeds,D*len(hs),eps,nu,style,sub)
    pilot=initial(sim,hs[0])
    A=sim.peak.copy()
    if mode=='nominal':pilot=np.broadcast_to(TH,pilot.shape)
    if root<0:
        est,raw,s=silent(sim,hs,pilot,mode=="pooled")
    else:
        est,raw,s=relay(sim,hs,pilot,root,mode,delivery)
    err=np.max(abs(est-sim.P),axis=(1,2))
    df=pd.DataFrame(dict(seed=seeds,eps=eps,noise=nu,root=root+1,style=style,sub=sub,mode=mode,
        levels=L,ratio=hs[1]/hs[0],duration=sim.t,first=hs[0],last=hs[-1],
        slots=len(sim.history),writes=sim.counts.sum(),frames=D*L if root>=0 else 0,
        v=sim.peak[:,0],p=sim.peak[:,1],vabs=sim.peak[:,2],pabs=sim.peak[:,3],
        feasible=(sim.peak.max(1)<=1),pilot_v=A[:,0],error=err,scaled=err*eps**(2/3)/nu,
        relerr=np.max(abs(est/sim.P-1),axis=(1,2)),smin=s.min(1),
        torque=sim.Umax,effort=sim.work))
    assert sim.counts.sum()==(N*D*(L+1) if root<0 else N*D+(N-1)*D*L+D-1)
    z=sim.raw()
    z.update(pilot=pilot,estimate=est,raw=raw,sv=s,hs=hs,seeds=np.asarray(seeds))
    if root>=0:z['frames']=sim.frames
    return df,z
