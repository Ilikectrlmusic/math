"""Direct nonlinear EL feedback, no scalar trajectory or command replay.
Only the prior draws and first six noisy measurements are paired with positive.py.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from joints import dyn
from itertools import product

def run(k,load,errors,L,h,t,ratio,T,seed,sub):
    nu=1.e-11;eps=1.e-5
    rng=np.random.default_rng(seed)
    # inverse inertia parameters at the common initial configuration
    d,B,beta=rng.uniform(size=(3,*k.shape))
    d=-.3025+.005*d;B=.8+.4*B;beta=.004*beta-.002
    for j,corner in enumerate(product([-1,1],repeat=3)):
        sg=np.array([corner,[-x for x in corner]]).T
        d[j]=-.3+.0025*sg[0];B[j]=1+.2*sg[1];beta[j]=.002*sg[2]
    P=np.stack([1/k+d*d/B,1/B,-d/B,load/k-d*beta/B,beta/B],axis=-1)
    n=len(k);i=np.arange(n)
    X=np.zeros((n,2,4))
    tape=[];clock=0.;peak=np.zeros((n,2));energy=np.zeros(n)
    def advance(end,U):
        nonlocal clock,X,peak,energy
        assert end>clock
        delta=(end-clock)/sub
        energy+=(U*U).sum((1,2))*(end-clock)
        for _ in range(sub):
            a=dyn(X,P,U,1.);b=dyn(X+a*delta/2,P,U,1.)
            c=dyn(X+b*delta/2,P,U,1.);e=dyn(X+c*delta,P,U,1.)
            X=X+delta*(a+2*b+2*c+e)/6
            peak=np.maximum(peak,abs(X[:,0,2:]-X[:,1,2:])/eps)
        clock=end
        tape.append((end,U.copy(),X.copy(),peak.copy()))
        return X[...,2:].copy()
    g=.004;shift=t+g
    assert 2*shift<1
    l=1/L;u=(1/ratio-2)/(1-l)
    F=np.zeros_like(P[...,:2]);F[...,0]=u
    safe=lambda w:np.copysign(np.maximum(abs(w),.004),w)
    a=((advance(h/2,F)[...,0]+errors[0])*2/h).clip(l*u-1,u+1)
    if u>1.e-14:
        left=((a-1)/u).clip(l,1);right=((a+1)/u).clip(l,1)
    else:left=np.full_like(k,l);right=np.ones_like(k)
    mid=(left+right)/2;rad=(right-left)/(2*mid)
    j=rad.argmin(1);p=(i,j);q=(i,1-j)
    r,s=rad[p],rad[q];diff=a[p]-a[q]
    ex=np.maximum(0,1+shift*(2*r-1)-2*r*s)/(s*(1+r)+shift*(1-r))
    w=np.zeros_like(k)
    start=advance(h,F)[...,0]+errors[1]
    w[p]=safe(-(2+np.where(r>.5,ex,0))*diff/mid[p])
    F[...,0]=u+w
    report=(advance(h*(1+g),F)[...,0]+errors[2]-start)[p]/(h*g)
    second=advance(h*(1+shift),F)[...,0]+errors[3]
    w[q]=safe((2*diff+report-a[p])/(mid[q]*(1-shift)))
    F[...,0]=u+w
    report2=(advance(h*(1+shift+g),F)[...,0]+errors[4]-second)[q]/(h*g)
    obs=advance(2*h,F)[...,0]+errors[5]
    kh=np.zeros_like(k)
    kh[p]=(((obs-start)[p]/h-a[p])/w[p]).clip(l,1)
    F[i,j,0]=u+(report2-a[p])/kh[p]
    obs=advance(3*h,F)[...,0]+errors[6]
    kh[q]=(((obs-second)[q]/((2-shift)*h)-a[q])/w[q]).clip(l,1)
    F[...,0]=u-(obs/h+a)/kh
    err=nu*rng.uniform(-1,1,(10,n,2,2))
    Y=advance(4*h,F)+err[0]
    early=peak.copy()
    # Local probes, then successively longer and stronger common motions
    center=np.zeros_like(F);center[...,0]=u-a/kh
    tri=np.array([[1.,0.],[0.,1.],[-1.,-1.]])
    fits=[];count=1
    for stage,(width,mag) in enumerate([(h,.03),(10*h,.25),((T-37*h)/3,.6)]):
        assert width>=h
        origin=Y
        slopes=[];forces=[]
        for vector in tri:
            if stage==0:U=center+mag*vector
            else:
                target=mag*vector-origin/(3*width)
                U=fit[...,2]+(fit[...,:2]@target[...,None])[...,0]
            yy=advance(clock+width,U)+err[count]
            slopes.append((yy-Y)/width);forces.append(U);Y=yy
            count+=1
        v=np.stack(slopes,axis=2)
        mat=np.concatenate([v,np.ones_like(v[...,:1])],axis=-1)
        fit=np.linalg.solve(mat,np.stack(forces,axis=2)).swapaxes(-1,-2)
        fits.append(fit.copy())
    assert abs(clock-T)<1.e-14
    est=np.stack([fit[...,0,0],fit[...,1,1],(fit[...,0,1]+fit[...,1,0])/2,
                  fit[...,0,2],fit[...,1,2]],-1)
    risk=abs(est-P).max((1,2))*T/nu
    times,torques,states,peaks=map(np.asarray,zip(*tape))
    # Compare secants to a corrected cumulative estimator on the identical runs.
    # The first seven probes are at pre-agreed times. These additional local
    # readings do not change any input, clock, or transmitted word.
    from longer import integrate
    extra=nu*rng.uniform(-1,1,(7,n,2,2))
    extra[...,0]=errors
    measured=states[...,2:]+np.concatenate([extra,err])
    corrected,plain=integrate(times,measured,torques,1.,at=range(len(times)-3,len(times)))
    corrected_risk=abs(corrected-P).max((1,2))*T/nu
    plain_risk=abs(plain-P).max((1,2))*T/nu
    # Additional observation endpoints must not be counted as torque changes.
    last=np.zeros(k.shape)
    for z in range(1,len(times)):
        new=np.any(torques[z]!=torques[z-1],axis=-1)
        assert (times[z-1]-last[new]>=h-1.e-15).all()
        last[new]=times[z-1]
    assert (times[-1]-last>=h-1.e-15).all()
    assert t+.5<=1 and 1+g+t<=1+shift+1e-14 and 1+shift+g+t<=2
    data=dict(plant=P,times=times,force=torques,state=states,peak=peaks,response=errors,
              probe=err,extra=extra,corrected=corrected,plain=plain,fit=np.asarray(fits),theta=est,leader=j)
    df=pd.DataFrame(dict(initial=early[:,0],transverse=early[:,1],v=peak.max(1),risk=risk,corr=corrected_risk,plain=plain_risk,
             effort=energy,torque=abs(torques).max((0,2,3)),absolute=abs(states[...,2:]).max((0,2,3))/T,
             index=i,ok=(peak.max(1)<1)&(abs(states[...,2:]).max((0,2,3))<T)))
    return df,data

def main():
    src=pd.read_csv('results/positive_cases.csv');tables=[]
    cases=[(i,.001,6) for i,row in src.iterrows() if row.lag in (.1,.49)]
    cases += [(28,.001,24),(28,.01,6),(28,.05,6),(28,.05,24)]
    with np.load('results/positive_raw.npz') as srcdata:
        for n,(i,T,sub) in enumerate(cases):
            p=src.iloc[i];x=srcdata['case%02d'%i]
            seed=500200+i
            d,arr=run(x[0],x[1],x[5:12],p.L,p.h_over_eps*1e-5,p.lag,p.h_over_eps/p.scale,T,seed,sub)
            for key in ['L','lag','scale','h_over_eps']:d[key]=p[key]
            for key,val in dict(id=n,case=i,T=T,seed=seed,sub=sub).items():d[key]=val
            np.savez_compressed('results/lift_%02d.npz'%n,**arr)
            tables.append(d)
            print(n,i,int(p.L),p.lag,p.scale,T,sub,int(d.ok.sum()),
                *np.round([d.initial.max(),d.transverse.max(),d.v.max(),d.risk.max(),d.plain.max(),d["corr"].max(),d.torque.max(),
                  d.absolute.max()],8),flush=True)
    df=pd.concat(tables,ignore_index=True)
    df.to_csv('results/lift.csv',index=False)
    for i in [16,19]:
        alt=next(z for z in tables if z.case.iat[0]==28 and z['T'].iat[0]==tables[i]['T'].iat[0] and z['sub'].iat[0]==6)
        print('grid',i,'risk diff',abs(alt.risk-tables[i].risk).max(),'v diff',abs(alt.v-tables[i].v).max(),'corrected',abs(alt['corr']-tables[i]['corr']).max())
if __name__=='__main__':main()
