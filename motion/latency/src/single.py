"""Normalized time (s in [0,1]) and speed (v-V)/rho.
Exact hold integration in extended precision. One exogenous, unacknowledged slot.
L=0 means one real scalar. Nonzero L counts the entire transcript alphabet.
"""
from itertools import product
from pathlib import Path
import numpy as np
import pandas as pd
r=np.longdouble
assert np.finfo(r).eps < 1.e-18, 'Use an x86 Linux platform with extended precision'
e=r('1e-4');n=r('1e-13');U=r('.5');t=e/50;delay=e/100
switch=np.sqrt(r(2))-1;shrink=1-r('1e-4')
def data(seeds,stress):
    if stress:
        pat=np.array(list(product([-1,1],repeat=8))).reshape(256,4,2)
        x=np.zeros((256,4));x[:,0]=.999;x[:,2]=.5
        return x,np.concatenate([pat[:,:2],np.zeros((256,1,2)),pat[:,2:]],axis=1)
    y=np.array([np.random.default_rng(seed).uniform(-1,1,14) for seed in seeds])
    return y[:,:4],y[:,4:].reshape(-1,5,2)
def run(h,L,z,noise,cut=switch,unsafe=False):
    h=r(str(h));g=U*(1-h);z=z.astype(r)
    m=np.stack([r('.95')+r('.05')*z[:,0],r('.15')+r('.05')*z[:,2]],1)
    f=np.stack([g*z[:,1],r('.1')*z[:,3]],1)
    hist=[];times=[];s=r(0)
    vel=np.zeros_like(m);impulse=vel.copy();pos=vel.copy()
    def hold(u,end):
        nonlocal s,pos,vel,impulse
        u=np.broadcast_to(u,m.shape)
        acc=(u-f)/m;dt=end-s
        assert dt>0
        pos=pos+dt*(vel+dt*acc/2)
        vel=vel+dt*acc
        impulse=impulse+dt*u
        obs=vel+noise[:,len(hist),:]*n
        hist.append(np.stack([u,acc,vel,obs,pos,impulse],-1))
        times.append(end);s=end
        return obs,impulse
    y1,_=hold(U,t);y2,_=hold(-U,2*t)
    a0=(2*U*t)/(2*y1-y2);f0=-a0*y2/(2*t)
    # Source measures its own bias. No use of the other plant or its observation.
    fsend=np.clip(f0[:,0],-g,g)
    if L:
        msg=np.clip(np.floor((fsend+g)*L/(2*g)),0,L-1)
        b=g-(2*msg+1)*g/L;d=U-g/L
    else:msg=fsend;b=-msg;d=U
    if unsafe:d=U
    hold(f0,2*t+delay)  # payload only available after this hold
    # identical decoded reference, two different local models
    y,P=hold(f0+a0*shrink*(b[:,None]+d),cut)
    yend,Pend=hold(f0+a0*shrink*(b[:,None]-d),r(1))
    ma=(P-cut*Pend)/(y-cut*yend)
    fb=Pend-ma*yend
    hist=np.array(hist)
    v=hist[...,2]
    df=pd.DataFrame(dict(h=float(h),L=L,cut=float(cut),scaled=np.maximum(abs(ma-m),abs(fb-f)).max(1)/n,
            v=abs(v[:,:,0]-v[:,:,1]).max(0)/e,absolute=abs(v).max((0,2)),tau=abs(hist[...,0]).max((0,2))/U,
            effort=(np.diff(np.r_[r(0),times])[:,None]*(hist[...,0]**2).sum(2)).sum(0)),dtype=float)
    df['ok']=df[['v','absolute','tau']].max(1)<=1
    return df,dict(plant=np.stack([m,f],2),times=times,trace=hist,send=msg,b=b,
           noise=noise*n,fit=np.stack([ma,fb],2),pilot=np.stack([a0,f0],2))
def main():
    cert=pd.read_csv('results/alphabet.csv');output=[];raw={}
    seed=np.arange(3182000,3182256)
    jobs=[(row.h,int(row.L),kind,switch,False) for row in cert.itertuples() for kind in ('random','signs')]
    jobs.extend([(.2,L,'random',r(str(cut)),bad) for L in (1,2,0) for cut,bad in
             [(.2,False),(.5,False),(.7,False),(switch,True)]])
    for mode in ('random','signs'):
        z,noise=data(seed,mode=='signs')
        raw[mode]=(z,noise)
    for j,(h,L,mode,cut,bad) in enumerate(jobs):
        d,q=run(h,L,*raw[mode],cut=cut,unsafe=bad)
        d['id']=j;d['case']=mode;d['index']=seed if mode=='random' else np.arange(len(seed))
        d['policy']='no_width' if bad else ('design' if cut==switch else 'time')
        if d['policy'].iat[0]=='design':
            c=cert[(cert.h==h)&(cert.L==L)].iloc[0]
            assert d.ok.all() and d.scaled.max()<c.upper and d.v.max()<c.pair
            assert d.absolute.max()<c.absolute
        if L:assert len(set(q['send']))<=L
        # Archive raw extended precision as decimal values, avoiding padding bytes.
        np.savez_compressed('results/scalar_%02d.npz'%j,**{k:np.array(x,dtype=r).astype('U36') for k,x in q.items()})
        output.append(d)
    tab=pd.concat(output,ignore_index=True);tab.to_csv('results/scalar.csv',index=False)
    agg=tab.groupby(['id','case','policy','h','L','cut']).agg(
         avg=('scaled','mean'),sd=('scaled','std'),peak=('scaled','max'),valid=('ok','sum'),
         force=('tau','max'),pair=('v','max'),effort=('effort','mean')).reset_index()
    agg.to_csv('results/single_summary.csv',index=False)
    print(agg[agg.h==.2].to_string(index=False))
if __name__=='__main__':main()
