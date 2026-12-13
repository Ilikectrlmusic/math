"""Finite realization of I, including positive delays and start spacing.
The second half of a hold never counts as an actuator update.
"""
from silent import cfg,eps,nu,rho,np,pd,Path,json,TH,Run,V,Q,N,inverse,model,W,estimate,E
from channels import graph,route

class Relay:
    def __init__(self,lag,mode):
        self.lag=lag
        self.edges=graph('ring',price=.05,k=2)
        self.log=[];self.receipts=[];self.frames=[];self.mode=mode
        self.last=np.full(N,-1.)
    def relay(self,frame,root,start,h):
        cost,path=route(self.edges,root)
        assert len(path)==3 and abs(cost-.30)<1.e-9
        sent=np.concatenate((frame[0],frame[1]),-1)[:,root,:].copy()
        self.frames.append(sent)
        seen={root:sent}
        clock=start+h/2
        for j in path:
            e=self.edges[j]
            assert e.src in seen
            for copy in range(e.k):
                assert clock-self.last[j]>=self.lag-1.e-18
                self.last[j]=clock
                tx=clock
                lag=self.lag
                for dest in e.dst:
                    success=copy==(1 if self.mode=='last' else (dest+len(self.frames))%2)
                    arrival=tx+lag*(1. if self.mode=='last' else .25+.25*(dest%4))
                    self.log.append([len(self.frames)-1,j,copy,dest,start,h,tx,arrival if success else -1])
                    assert arrival < start+h
                    if success:seen[dest]=seen[e.src].copy()
                clock+=lag
        data=np.stack([seen[j] for j in range(N)],1)
        assert np.all(data==sent[:,None,:])
        self.receipts.append(data)
        return data[...,:2],data[...,2:]
def solve_map(slopes,commands):
    slopes=np.stack(slopes,2);commands=np.stack(commands,2)
    L=np.linalg.solve(np.concatenate([slopes,np.ones_like(slopes[...,:1])],-1),commands)
    return L[...,:2,:].swapaxes(-1,-2),L[...,2,:]
def apply(M,z):return (M@z[...,None])[...,0]

def run(seeds,noise,lag,mode='last',sub=4,style='uniform',reset=True,amp=.45,steps=2):
    t0=.08*eps;end=36.*eps;tau=3*eps
    L=3;R=3.;K=2;n=steps;lam=(tau/eps)**(1./K)
    h=tau*R**np.arange(n+1);h=h/h.sum()*tau
    old=t0;cls=Relay(lag,mode)
    # This finite example uses a 16-slot guard (3 hops x 2 attempts per hop).
    # If the deadline is too short, use a silent update in the time section.
    count=3+1+L+2*K*(1+n)+4
    sim=Run(seeds,2*count,eps,noise,style,sub)
    sim.errors[:,0]=0;sim.obs.fill(0)
    all_write=np.ones(N,bool);hold_mask=~all_write
    def step(U,h,wr=all_write):
        U=np.broadcast_to(U,sim.P.shape[:2]+(2,)).copy()
        v=sim.obs[...,2:];t=sim.t
        sim.hold(U,h/2,wr)
        mid=sim.obs[...,2:]
        sim.hold(U,h/2,hold_mask)
        return U,(v,mid),t,h
    pilot=[];uc=[]
    for w in W:
        state=step(inverse(TH,Q,V,w),t0)
        pilot.append((sim.obs[...,2:]-state[1][0])/t0)
        uc.append(state[0])
    Mh,Fh=solve_map(pilot,uc)
    state=step(Fh,t0)
    def more(state,H,root):
        U,obs,t,h=state;v,mid=obs
        if root is not None:
            assert h>=16*lag-1.e-20
            a,b=cls.relay(obs,root,t,h)
            v=v-a;mid=mid-b
        corr=2*(mid-v)/h
        if reset:corr=corr+(2*mid-v)/H
        u=U-apply(Mh,corr)
        if root is not None:u[:,root]=U[:,root]
        return step(u,H,all_write if root is None else np.arange(N)!=root)
    for H in np.geomspace(t0,tau,L+1)[1:]:
        state=more(state,H,3 if state[-1]>=16*lag else None)
    anchor=state[0]
    xp=[(sim.obs[...,2:]-state[1][0])/tau];up=[anchor]
    for axis in np.eye(2):
        change=inverse(TH,Q,V,axis)-model(TH,Q,V)[3]
        for k in range(1,K+1):
            start=sim.obs[...,2:]
            u=anchor+((3/lam)*change if k==1 else lam*(avg-anchor))
            state=step(u,h[0])
            avg=u*(h[0]/tau)
            for H in h[1:]:
                state=more(state,H,3)
                avg=avg+state[0]*(H/tau)
        xp.append((sim.obs[...,2:]-start)/tau);up.append(avg)
    M,F=solve_map(xp,up)
    time=sim.t
    goal=amp*rho*E[[0,1,3,2]]
    prev=np.zeros(2)
    for pt,beta in zip(goal,[.25,.62,.82,1.]):
        H=time+beta*(end-time)-sim.t
        u=F+apply(M,(pt-prev)/H)
        state=step(u,H)
        prev=pt
    z=sim.raw()
    # Re-join the two half intervals before applying the four-endpoint estimator.
    coarse=dict(initial_obs=z['initial_obs'],**{k:z[k][1::2] for k in ('times','command','obs')})
    fit=estimate(coarse)[0]
    err=np.max(abs(np.clip(fit,.95*TH,1.05*TH)-sim.P),axis=(1,2))*rho/noise
    z.update(seeds=np.array(seeds),log=np.array(cls.log),frames=np.array(cls.frames),
        delivered=np.array(cls.receipts),pre_M=M,pre_F=F,estimated=fit)
    assert abs(sim.t-end)<1.e-16 and len(z['times'])==2*count
    assert len(cls.log)==12*len(cls.frames)
    d=pd.DataFrame(dict(seed=seeds,noise=noise,delay=lag,mode=mode,style=style,reset=reset,amp=amp,
        n=steps,writes=sim.counts.sum(),attempts=len(cls.log)//2,
        v=sim.peak[:,0],p=sim.peak[:,1],vabs=sim.peak[:,2],pabs=sim.peak[:,3],
        ok=sim.peak.max(1)<=1,scaled=err,torque=sim.Umax,effort=sim.work,
        pilot_peak=z['peaks'][:2*(4+L),:,0].max(0),
        axis_peak=z['peaks'][2*(4+L):-8,:,0].max(0),final_peak=z['peaks'][-8:,:,0].max(0)))
    return d,z
def main():
    jobs=[{},dict(mode='different'),dict(style='corners'),dict(reset=False),
         dict(steps=1),dict(amp=.8),dict(amp=.1)]
    out=[];j=0
    for noise in [1.e-8,1.e-9]:
        for conf in jobs+[dict(lag=2e-9)]:
            d,z=run(range(3201000,3201064),noise,**dict({'lag':1.2e-8},**conf))
            print(j,'pass',d.ok.sum(),d.writes.iat[0],d.attempts.iat[0],
                  *np.round([d.pilot_peak.max(),d.axis_peak.max(),d.final_peak.max(),
                    d.scaled.mean(),d.torque.max()],5),flush=True)
            d['id']=j;out.append(d)
            np.savez_compressed('results/delay_%02d.npz'%j,**z)
            j+=1
    pd.concat(out,ignore_index=True).to_csv('results/delay.csv',index=False)
if __name__=='__main__':main()
