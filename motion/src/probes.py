"""Ideal local identification vs wrong plant data and perturbed pilot readings.
The perturbed pilot is followed by accurate observations to isolate one source of error.
"""
from trials import library,trial,c,th,T,Q,V,TemporaryDirectory
from pathlib import Path
import numpy as np
import pandas as pd

def mech(P,q,v):
    a,b,d,m,n=P.T
    x,y=q.T;u,w=v.T
    co=d*np.cos(y);sn=d*np.sin(y);g=c['g']
    F=np.column_stack([m*g*np.cos(x)-sn*(2*u*w+w*w),sn*u*u])+n[:,None]*g*np.cos(x+y)[:,None]
    return a+b+2*co,b+co,b,F

def rhs(P,t,X,U):
    i,j,k,f=mech(P,Q+t*V+X[:,:2],V+X[:,2:])
    x,y=(U-f).T
    return np.column_stack([X[:,2:],np.column_stack([k*x-j*y,i*y-j*x])/(i*k-j*j)[:,None]])

def pulse(P,h,commands=None):
    x=np.zeros((5,4));t=0.; e0=np.zeros(4)
    obs=[V+x[:,2:]]
    for U in (np.array([[0.,0.],[1.,0.],[0.,1.]]) if commands is None else commands):
        # Small absolute change in v is carried in deviations in the solver.
        for step in range(8):
            z=h/8
            k1=rhs(P,t,x,U); k2=rhs(P,t+z/2,x+z*k1/2,U)
            k3=rhs(P,t+z/2,x+z*k2/2,U);k4=rhs(P,t+z,x+z*k3,U)
            x+=z/6*(k1+2*k2+2*k3+k4);t+=z
            e0=np.maximum(e0,[np.ptp(x[:,2:],axis=0).max(),np.ptp(x[:,:2],axis=0).max(),abs(x[:,2:]).max(),abs(x[:,:2]).max()])
        obs.append(V+x[:,2:])
    return np.array(obs),x,e0

def estimate(obs,h):
    u,v,w=np.diff(obs,axis=0)/h
    R=np.stack([v-u,w-u],axis=2)
    M=np.linalg.inv((R+R.transpose(0,2,1))*.5)
    F=-(M@u[...,None])[...,0]
    b=M[:,1,1]
    a=M[:,0,0]+b-2*M[:,0,1]
    d=(M[:,0,1]-b)/np.cos(Q[1])
    _,_,_,C=mech(np.column_stack([a,b,d,0*a,0*a]),np.tile(Q,(5,1)),np.tile(V,(5,1)))
    g1,g2=(F-C).T
    m=(g1-g2)/(c['g']*np.cos(Q[0]))
    n=g2/(c['g']*np.cos(Q.sum()))
    return np.column_stack([a,b,d,m,n])
def run():
    rows=[];data={}
    with TemporaryDirectory() as td:
        lib=library(td)
        for eps in [1e-4,1e-5,1e-6]:
            delta=.02*eps**(7/6)
            for seed in range(12):
                rng=np.random.default_rng(683200+seed)
                P=th*(1+rng.uniform(-.05,.05,th.shape))
                obs,init,peak=pulse(P,delta)
                W=rng.uniform(-1,1,obs.shape)
                items=[('informed',P,False),('nominal',th,False)]
                for err in [0,1e-12,1e-10]:
                    items.append((f'pilot_{err}',estimate(obs+err*W,delta),True))
                data[f'{eps}_{seed}_P']=P
                data[f'{eps}_{seed}_obs']=obs
                data[f'{eps}_{seed}_noise']=W
                for key,p,use in items:
                    entry=dict(seed=683200+seed,eps=eps,mode=key,ident_error=np.max(abs((p-P)/P)),duration=delta if use else 0.)
                    # A large inconsistency with the 5% prior is a failure, not a discarded sample.
                    if np.max(abs(p/th-1))>.25:
                        rows.append(dict(**entry,status='invalid_estimate',sample_feasible=False))
                        continue
                    t=3*delta if use else 0.
                    H=(T-t)/np.ceil((T-t)/(c['Hfactor']*eps**(1/3)))
                    c['lambda']=.22/H
                    r,tr=trial(lib,'full','table',eps,5,3,replace=p,plant=P,initial=init if use else None,begin=t)
                    values=['vel','pos','vtask','qtask']
                    for j,(k,d) in enumerate(zip(values,[eps,eps**1.25,eps**(2/3),eps**(2/3)])):
                        entry[k]=max(peak[j]/d if use else 0,r[k])
                    rows.append(dict(**entry,status='integrated',
                                     sample_feasible=all(entry[k]<=1 for k in values),
                                     packets=r['packets']+15*use))
    df=pd.DataFrame(rows)
    df.to_csv('results/probes.csv',index=False)
    np.savez_compressed('results/probes.npz',**data)
    print(df.groupby(['eps','mode']).agg(success=('sample_feasible','sum'),integrated=('vel','count'),
             vworst=('vel','max'),pworst=('pos','max'),est_error=('ident_error','max')).to_string())
if __name__=='__main__':run()
