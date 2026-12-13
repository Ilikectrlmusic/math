"""Inverse affine interpolation at the pilots, two terminal estimates on identical data."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
from certify import cases,inputs
from channels import Channel,graph
from plant import Q,V,TH,N,D,W,G,Run,inverse,model,solve,np
import pandas as pd

def transform(weights=None):
    x,y=Q;u,w=V
    c1=-np.sin(y)*(2*u*w+w*w)
    c2=np.sin(y)*u*u
    a=np.array([1.,-1.,-1.,1.,0.,0.])
    b=np.array([0.,0.,0.,1.,0.,0.])
    c=np.array([0.,1.,0.,-1.,0.,0.])/np.cos(y)
    f=(np.array([0.,0.,0.,0.,1.,-1.])+(c2-c1)*c)/(G*np.cos(x))
    e=(np.array([0.,0.,0.,0.,0.,1.])-c2*c)/(G*np.cos(x+y))
    if weights is None:weights=[.66,-.345,.90,.033,-.0044]
    return np.stack([a,b,c,f,e])-np.array(weights,float)[:,None]*np.array([0,1,-1,0,0,0])
def left_estimate(cum,weights=None):
    z,y,b=map(lambda a:np.stack(a,2),zip(*cum))
    # independent inverse maps for each sample and each arm
    zz=np.linalg.inv(z)
    L=(zz[..., :,None,:,None]*np.eye(2)[:,None,:]).reshape(*z.shape[:2],6,6)
    L=transform(weights)@L
    A=L@y.reshape(*z.shape[:2],6,5)
    U=L@b.reshape(*z.shape[:2],6,1)
    t=np.linalg.solve(A,U)[...,0]
    return np.clip(t,.95*TH,1.05*TH),t,np.max(abs(A-np.eye(5)).sum(-1),axis=(-2,-1))
def run(case,seeds,root,style='uniform',vertices=False,sub=8,make_sim=Run,eps=1e-6,directions=W,weights=None):
    nu,steps,_=inputs(case)
    hs=np.asarray(steps,float)
    h0=hs[0];H=sum(hs[1:])
    link=Channel(graph('ring',k=2),root)
    sim=make_sim(seeds,D*len(steps),eps,float(nu),style,sub)
    if vertices:
        # Each physical arm visits each of its 32 corners, with different permutations.
        pattern=(np.arange(len(seeds))[:,None]*np.array([3,5,7,11,13])+np.arange(N))%32
        sim.P=TH*(1+.05*(2*((pattern[...,None]>>np.arange(5))&1)-1))
    # This variant uses the exactly known initial state.
    sim.errors[:,0]=0.;sim.obs.fill(0.);sim.initial_reading.fill(0.)
    pilots=[];Y=0.;U=0.
    for w in directions:
        prev=sim.obs[...,2:]
        y,u=sim.hold(inverse(TH,Q,V,w),h0)
        Y=Y+y;U=U+u
        pilots.append((sim.obs[...,2:]-prev)/h0)
    slopes=np.stack(pilots,axis=-2)
    b=slopes.mean(-2)
    B=(slopes.swapaxes(-1,-2)@directions)*(2/27)
    i,j,k,f=model(TH,Q,V)
    M0=np.stack([i,j,j,k],axis=-1).reshape(N,2,2)
    M=M0@np.linalg.inv(B)
    def mul(x):return (M@x[...,None])[...,0]
    bias=f-mul(b)
    path=[];cum=[];data=[]
    for leg,j in enumerate((2,0,1)):
        force=inverse(TH[root],Q,V,directions[j])
        ysum=0.;usum=0.
        for k,h in enumerate(hs[1:]):
            payload=np.concatenate([sim.obs[:,root:root+1,2:],pilots[j][:,root:root+1]],axis=-1)
            frame=link(len(path),root,payload);path.append(payload[:,0])
            rel=sim.obs[...,2:]-frame[...,:2]
            if not k:tau=bias+mul(frame[...,2:]-rel/h)
            else:tau=tau-mul((rel-old)/hs[k]+rel/h)
            old=rel
            tau[:,root]=force
            mask=np.arange(N)!=root
            if leg and not k:mask[root]=True
            y,u=sim.hold(tau,h,mask)
            ysum=ysum+y;usum=usum+u
        data.append((ysum/H,usum/H))
        Y=Y+ysum;U=U+usum
        z=np.concatenate([sim.obs[...,2:],np.full_like(sim.obs[...,:1],sim.t)],axis=-1)
        cum.append((z/H,Y/H,np.broadcast_to(U/H,sim.P.shape[:2]+(2,))))
    ls,unclipped,sv=solve(data)
    est,raw,eta=left_estimate(cum,weights)
    L=len(hs)-1
    assert sim.counts.sum()==N*D+(N-1)*D*L+D-1 and len(link.attempts)==18*L
    scale=1e-4/float(nu) if eps==1e-6 else eps**(2/3)/float(nu)
    err=lambda p:abs(p-sim.P).max(axis=(1,2))*scale
    frame=pd.DataFrame(dict(seed=seeds,root=root+1,policy=case[0],style=style,vertices=vertices,
        writes=sim.counts.sum(),attempts=len(link.attempts),levels=L,
        v=sim.peak[:,0],p=sim.peak[:,1],vabs=sim.peak[:,2],pabs=sim.peak[:,3],
        ls=err(ls),ls_raw=err(unclipped),cumulative=err(est),cum_raw=err(raw),
        eta=eta,sv=sv.min(1),effort=sim.work,torque=sim.Umax))
    out=sim.raw()
    out.update(seeds=np.array(seeds),hs=hs,attempts=link.attempts,delivered=np.array(link.output),
        frames=np.array(path),slopes=slopes,M_est=M,F_est=bias,ls=ls,ls_raw=unclipped,cum=est,cum_raw=raw)
    return frame,out
def main():
    import json
    cert=json.loads(Path('results/certificate.json').read_text())
    bounds=json.loads(Path('results/cumulative.json').read_text())
    output=[];idx=0
    for ix in (3,2,0):
        case=cases[ix]
        lim=bounds[case[0]];base=cert[case[0]]
        for style,vertices,n in [('uniform',False,256),('corners',True,64),('alternating',True,32)]:
            for root in range(N):
                df,z=run(case,range(1372000,1372000+n),root,style,vertices)
                for k,v in zip(['v','vabs','p','pabs'],['velocity','vabs','position','qabs']):
                    assert df[k].max()<lim[v]
                assert df.eta.max()<lim['eta']
                assert df.sv.min()>base['terminal']['smin_lower']
                assert df.cum_raw.max()<lim['scaled']
                assert df.ls_raw.max()<base['terminal']['scaled']
                df['id']=idx
                output.append(df)
                print(idx,case[0],style,root+1,n,*[round(v,4) for v in (df.v.max(),df.ls.median(),df.ls.max(),df.cumulative.median(),df.cumulative.max())],flush=True)
                np.savez_compressed('results/proof_%02d.npz'%idx,**z)
                idx+=1
    pd.concat(output,ignore_index=True).to_csv('results/verified.csv',index=False)
if __name__=='__main__':main()
