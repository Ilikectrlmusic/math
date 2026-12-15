"""Matched numbers of pilot commands. Same estimate/update procedure and same clipping.
Includes a three-direction estimator with a geometric schedule for the sharp asymptotic bound.
"""
import numpy as np, pandas as pd
import common as cc
from run_common import plant
from trials import library,trial,c,T,TemporaryDirectory
from pathlib import Path

def experiment(P,eps,nu,seed,key):
    ds=cc.durations(eps,nu)
    # Compare the same number of pilot readings, using least squares over ALL past pulses.
    # Same lengths -> unweighted LS. For unequal lengths, scale the residual by h
    # to avoid over-weighting differenced measurement noise on the shortest pulses.
    if key=='fixed':ds[:]=ds[0]
    if key=='fixed2':ds[:]=2*ds[0]
    if key=='equal_time':ds[:]=ds.mean()
    three=key=='simplex'
    width=3 if three else 4
    W=(3*np.array([[1.,0.],[-.5,np.sqrt(3)/2],[-.5,-np.sqrt(3)/2]])) if three else cc.W
    Wn=cc.noise_records(len(ds),seed+100000)*nu
    x=np.zeros((len(P),4)); t=0.
    obs=[cc.sense(t,x)+Wn[0]]
    us=[];xs=[x.copy()];ts=[t];fit=[]; errors=[];a_hist=[];b_hist=[]
    est=cc.th.copy();peak=np.zeros(4)
    for h in ds:
        M,F=cc.matrix(est,obs[-1][:,:2],obs[-1][:,2:])
        accel=W[:,None,:]+(cc.V-obs[-1][:,2:])/(width*h)
        U=F+np.einsum('iab,jib->jia',M,accel)
        for u in U:
            z=h/8
            for _ in range(8):
                k1=cc.rhs(P,t,x,u)
                k2=cc.rhs(P,t+z/2,x+z*k1/2,u)
                k3=cc.rhs(P,t+z/2,x+z*k2/2,u)
                k4=cc.rhs(P,t+z,x+z*k3,u)
                x+=z/6*(k1+2*k2+2*k3+k4)
                t+=z
                peak=np.maximum(peak,[np.ptp(x[:,2:],axis=0).max(),np.ptp(x[:,:2],axis=0).max(),abs(x[:,2:]).max(),abs(x[:,:2]).max()])
            xs.append(x.copy());ts.append(t)
            obs.append(cc.sense(t,x)+Wn[len(obs)])
        us.append(U)
        block=np.array(obs[-width-1:])
        if three:block=np.concatenate((block,block[-1:]))
        Y=cc.design(block[:,:,:2],block[:,:,2:],h)[:,:2*width]
        B=U.transpose(1,0,2).reshape(len(P),width*2)
        a_hist.append(h*Y);b_hist.append(h*B)
        y,b=np.concatenate(a_hist,axis=1),np.concatenate(b_hist,axis=1)
        if three:y,b=Y,B
        raw=np.array([np.linalg.lstsq(i,j,rcond=None)[0] for i,j in zip(y,b)])
        est=np.clip(raw,cc.LOW,cc.HIGH)
        fit.append(raw);errors.append(abs(est/P-1).max())
    r=dict(pilot_vel=peak[0]/eps,pilot_pos=peak[1]/eps**1.25,pilot_vtask=peak[2]/eps**(2/3),pilot_qtask=peak[3]/eps**(2/3),
           pilot_count=len(P)*width*len(ds),pilot_duration=t,ident_error=errors[-1],pilot_u=abs(np.array(us)).max(),
           pilot_u2=np.sum(np.array(us)**2*ds[:,None,None,None]))
    z=dict(commands=us,obs=obs,states=xs,times=ts,theta=P,raw=fit,errors=errors,steps=ds)
    return r,z,est,x

def main():
    out=[];raw={}
    eps=1.e-6;nu=1.e-9
    with TemporaryDirectory() as td:
        D=library(td)
        for seed in range(814000,814064):
            P=plant(seed)
            for key in ('fixed','fixed2','equal_time','geometric','simplex'):
                r,R,est,x=experiment(P,eps,nu,seed,key)
                t=r['pilot_duration'];H=(T-t)/np.ceil((T-t)/(c['Hfactor']*eps**(1/3)))
                c['lambda']=.22/H
                m,tr=trial(D,'full','table',eps,6,7,margin=.16,replace=est,plant=P,initial=x,begin=t,noise=nu,seed=seed-683200+1,qnoise=nu)
                R['main']=tr
                cols=['vel','pos','qtask','vtask']
                for k in cols:r[k]=max(r['pilot_'+k],m[k])
                r.update(case=len(out),seed=seed,eps=eps,noise=nu,scheme=key,packets=m['packets']+r['pilot_count'],
                         peak_torque=max(m['torque_max'],r['pilot_u']),torque_sq=m['power_integral']+r['pilot_u2'],
                         pilot_ok=max(r['pilot_'+k] for k in cols)<=1,sample_feasible=max(r[k] for k in cols)<=1)
                for k,z in R.items():raw[str(len(out))+'_'+k]=z
                out.append(r)
            if (seed-814000)%8==0:print(seed,flush=True)
    df=pd.DataFrame(out)
    df.to_csv('results/budget.csv',index=False)
    np.savez_compressed('results/budget.npz',**raw)
    print(df.groupby('scheme').agg(n=('seed','size'),success=('sample_feasible','sum'),pilot=('pilot_ok','sum'),
           vel=('vel','max'),pos=('pos','max'),gain=('ident_error','median'),commands=('packets','mean'),
           pilot_commands=('pilot_count','mean'),pilot_duration=('pilot_duration','mean')).to_string())
if __name__=='__main__':main()
