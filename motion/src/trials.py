"""No network input. Compile the double-precision test plant in a temporary directory."""
import ctypes as ct
from tempfile import TemporaryDirectory
from pathlib import Path
import subprocess
import numpy as np
import pandas as pd
import time
from prices import Q,V,T,th,c,nominal

def library(d):
    lib=Path(d)/'plant.so'
    subprocess.run(['c++','-O3','-std=c++17','-shared','-fPIC','-Wall','-Wextra','src/held.cpp','-o',str(lib)],check=True)
    D=ct.CDLL(str(lib)); I,P=ct.c_int,ct.c_void_p
    D.forward.argtypes=[I,P,P,I,P,P,I,I,I,P,P,P,P]
    D.check_load.argtypes=[P,P,P]
    D.check_load.restype=None
    return D

def trial(D,kind,rule,eps,cuts=8,policy=0,margin=None,replace=None,plant=None,initial=None,begin=0.,noise=0.,seed=0,qnoise=0.):
    ticks=time.perf_counter(); ids=c['arms'][kind]
    N=len(ids)
    K=int(np.ceil((T-begin)/(c['Hfactor']*eps**(1/3))))
    t=np.linspace(0,T,K+1)
    sh=np.full(N,.5)
    if rule=='table':
        tab=np.loadtxt('results/centre.csv',skiprows=1,delimiter=',')
        b=np.column_stack([np.interp(t,tab[:,0],v) for v in tab[:,1:3].T])
    elif rule=='pivot':
        b=nominal(t)[:,0,:].copy()
        b[[0,-1]]=0
        sh=np.array([.05 if j==0 else .95 for j in ids])
    elif rule in ['synchronous','direct']:
        b=np.zeros((K+1,2))
    else:raise ValueError(rule)
    assert rule!='pivot' or kind in ['pair','replicas']
    params=th[ids].copy()
    if replace is not None:params=replace.copy()
    eta=c['margin'] if margin is None else margin
    config=np.asarray([*(Q+begin*V),*V,c['g'],T-begin,eps,eta,c['frequency_floor'],c['lambda'],noise,seed,qnoise])
    tot=np.zeros(8+N);trace=np.zeros((K,6+N))
    ar=[params,config,b,sh,tot,trace]
    assert all(z.dtype==np.float64 and z.flags.c_contiguous for z in ar)
    A,B,C,E,G,H=[z.ctypes.data for z in ar]
    real=np.ascontiguousarray(params if plant is None else plant,dtype=np.float64)
    x0=np.zeros((N,4)) if initial is None else np.ascontiguousarray(initial,dtype=np.float64)
    assert real.shape==params.shape==(N,5) and x0.shape==(N,4)
    res=D.forward(N,A,B,K,C,E,int(rule!='synchronous'),cuts,policy,G,H,real.ctypes.data,x0.ctypes.data)
    if res:raise RuntimeError(res)
    row=dict(kind=kind,rule=rule,eps=eps,cuts=cuts,ablation=policy,margin=eta,K=K,
        vel=tot[0]/eps,pos=tot[1]/eps**1.25,
        vtask=tot[2]/eps**(2/3),qtask=tot[3]/eps**(2/3),power_integral=tot[4],
        torque_max=tot[5],packets=int(tot[8:].sum()),priced=int(tot[6]),
        scaled=tot[6]*np.sqrt(eps),min_interval=tot[7],elapsed=time.perf_counter()-ticks)
    for i,Ci in enumerate(tot[8:]):row[f'arm{i+1}']=int(Ci)
    row['sample_feasible']=max(row[k] for k in ['vel','pos','vtask','qtask'])<=1
    return row,trace

def tasks():
    for kind,rule in [('full','synchronous'),('full','direct'),('full','table'),('pair','pivot'),('replicas','pivot')]:
        for eps in c['eps']:yield kind,rule,eps,8,0
    for kind,rule in [('full','synchronous'),('full','table'),('pair','pivot')]:
        for eps in [1e-4,1e-6,1e-8]:
            yield kind,rule,eps,24,0
            yield kind,rule,eps,8,1
            yield kind,rule,eps,8,2

def run():
    dat=[];logs={}
    with TemporaryDirectory() as d:
        D=library(d)
        for j,args in enumerate(tasks()):
            row,tr=trial(D,*args)
            row['archive_key']=f'run{j:03d}'
            logs[row['archive_key']]=tr
            dat.append(row)
            print(*args,*[round(row[k],5) for k in ['vel','pos','vtask','qtask','scaled']],row['sample_feasible'],flush=True)
    pd.DataFrame(dat).to_csv('results/trials.csv',index=False)
    np.savez_compressed('results/traces.npz',**logs)
if __name__=='__main__':run()
