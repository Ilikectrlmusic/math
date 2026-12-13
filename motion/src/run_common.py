"""Stage comparisons. Run from motion/. Designs and main validation sets recorded in notes/experiment.md."""
from common import pilot, th, c, np
from trials import library, trial, T, TemporaryDirectory
import pandas as pd
from pathlib import Path
import sys

def plant(seed):
    return th*(1+np.random.default_rng(seed).uniform(-.05,.05,th.shape))

def run_one(D,seed,eps,noise,qratio=0.,scheme='staged',policy=4,style='uniform',cuts=6,margin=.10):
    P=plant(seed)
    if scheme=='triangle':
        from balanced import inertia,fit,pulse
        from common import LOW,HIGH,noise_records
        M,F=inertia(th)
        W=5*np.array([[1.,0.],[-.5,np.sqrt(3.)/2],[-.5,-np.sqrt(3.)/2]])
        U=(F[...,None]+M@W.T).transpose(2,0,1)
        h=.09*eps
        obs,x,peak=pulse(P,h,U)
        obs+=noise*noise_records(1,seed+100000,style)[:4,:,2:]
        raw=fit(obs,U,h)
        est=np.clip(raw,LOW,HIGH)
        R=dict(steps=[h],commands=U,theta=P,obs=obs,states=x,raw=raw)
        r=dict(pilot_count=15,rounds=3,pilot_min=h,pilot_duration=h*3,
            excitation=5.,ident_error=np.max(abs(est/P-1)),raw_error=np.max(abs(raw/P-1)),
            inf_error=np.max(abs(est-P)),smin=np.nan,pilot_vel=peak[0]/eps,pilot_pos=peak[1]/eps**1.25,
            pilot_vtask=peak[2]/eps**(2/3),pilot_qtask=peak[3]/eps**(2/3),pilot_u=abs(U).max(),pilot_u2=h*np.sum(U**2))
        r['pilot_ok']=max(r['pilot_'+k] for k in ['vel','pos','vtask','qtask'])<=1.
    else:
        r,R,est,x=pilot(P,eps,noise,seed+100000,style,qratio,scheme,sub=8 if cuts==6 else 24)
    t=r['pilot_duration']
    H=(T-t)/np.ceil((T-t)/(c['Hfactor']*eps**(1/3)))
    c['lambda']=.22/H
    r.update(seed=seed,eps=eps,noise=noise,qratio=qratio,scheme=scheme,policy=policy,style=style,cuts=cuts,margin=margin)
    m,tr=trial(D,'full','table',eps,cuts,policy,margin=margin,replace=est,plant=P,initial=x,begin=t,
               noise=noise,seed=seed-683200+1,qnoise=qratio*noise)
    for k in ('vel','pos','vtask','qtask'):
        r['main_'+k]=m[k]
        r[k]=max(r['pilot_'+k],m[k])
    r.update(packets=r['pilot_count']+m['packets'],min_interval=min(r['pilot_min'],m['min_interval']),
        peak_torque=max(r['pilot_u'],m['torque_max']),torque_sq=r['pilot_u2']+m['power_integral'],
        sample_feasible=r['pilot_ok'] and m['sample_feasible'], elapsed_main=m['elapsed'])
    R['main']=tr
    return r,R

def batch(phase):
    if phase=='paired':
        for seed in range(683200,683224):
            for noise in (1.e-10,1.e-9):
                for qratio in (0.,1.):
                    yield (seed,1.e-6,noise,qratio)
            for scheme in ('short','long','frozen'):
                yield (seed,1.e-6,1.e-9,0.,scheme)
            yield (seed,1.e-6,1.e-9,0.,'staged',3)
            yield (seed,1.e-6,1.e-9,0.,'staged',5)
    elif phase=='clipped':
        for seed in range(683200,683224):
            for qratio in (0.,1.):
                for noise in (1.e-9,1.e-8):
                    yield (seed,1.e-6,noise,qratio,'staged',6)
    elif phase=='deadband':
        for seed in range(683200,683224):
            for noise in (1.e-9,1.e-8):
                yield (seed,1.e-6,noise,1.,'staged',7)
    elif phase=='holdout':
        for seed in range(814000,814064):
            for scheme in ('short','long','staged','triangle'):
                yield (seed,1.e-6,1.e-9,1.,scheme,7,'uniform',6,.16)
            yield (seed,1.e-6,1.e-8,1.,'staged',7,'uniform',6,.16)
    elif phase=='stress':
        for seed in range(816000,816016):
            for style in ('fixed','alternate','corner'):
                yield (seed,1.e-6,1.e-8,1.,'staged',7,style,6,.16)
            for eps in (1.e-4,1.e-5):
                yield (seed,eps,1.e-8,1.,'staged',7,'uniform',6,.16)
        for seed in range(814000,814008):
            for noise in (1.e-9,1.e-8):
                yield (seed,1.e-6,noise,1.,'staged',7,'uniform',24,.16)
                yield (seed,1.e-6,noise,1.,'staged',7,'uniform',6,.10)
    else: raise ValueError(phase)

def run(phase='paired'):
    out=[];path=Path('results')
    with TemporaryDirectory() as d:
        D=library(d)
        data={}
        for ix,case in enumerate(batch(phase)):
            r,R=run_one(D,*case)
            r['case']=ix
            for k,z in R.items():data[str(ix)+'_'+k]=z
            out.append(r)
            if ix%20==0:print(phase,ix,r['sample_feasible'],r['vel'],r['pos'],flush=True)
    df=pd.DataFrame(out)
    df.to_csv(path/(phase+'.csv'),index=False)
    np.savez_compressed(path/(phase+'.npz'),**data)
    print(df.groupby(['eps','noise','qratio','scheme','policy','margin','style','cuts']).agg(
        n=('seed','size'),passed=('sample_feasible','sum'),pilot=('pilot_ok','sum'),
        maxv=('vel','max'),maxp=('pos','max'),task=('vtask','max'),pilotv=('pilot_vel','max'),
        error=('ident_error','max'),packets=('packets','mean')).to_string())
if __name__=='__main__':run(*sys.argv[1:])

