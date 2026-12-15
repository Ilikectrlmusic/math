"""Paired perturbations, protocol ablations and out-of-model stresses. No network I/O."""
import argparse,json,csv,time
from fractions import Fraction as F
from pathlib import Path
import pandas as pd
import numpy as np
from src.policy import Library
from src.plant import Tree,inputs,simulate,Perturb
from src.timing import Timing
from .helpers import records,input_row


def settings(lib,L,d,cfg):
    records=[lib.designs[L,d,c,True] for c in (False,True)]
    ts=[Timing(r) for r in records]
    ds=[lib.timing[r['name'],'clean'] for r in records]
    base=min(F(r['step']) for r in ds)
    v=min(F(lib.timing[r['name'],'sensor']['nu'])*base/F(a['step']) for r,a in zip(records,ds))
    res=min(F(lib.timing[r['name'],'residual']['rho']) for r in records)
    scenarios={
        'clean':(base,{}),
        'late4':(min(4*base,F(9,10*d)),{}),
        'late100':(min(100*base,F(9,10*d)),{}),
        'drop':(base,dict(loss=True)),
        'flip':(base,dict(flip=True)),
        'quantized':(base,dict(resolution=1/256)),
        'sensor':(base/2,dict(nu=v)),
        'residual':(base/2,dict(rho=res)),
        'both':(base/2,dict(nu=v/2,rho=res/2)),
        'large_noise':(base,dict(nu=.001)),
        'large_residual':(base,dict(rho=.01)),
        'one_window':(base,dict(nu=.001,fast_only=True)),
        'unbraked':(base,dict(reset=False)),
        'no_padding':(base,dict(padding=False,nu=1.e-6)),
        'independent_clock':(base,dict(jitter=.2))}
    assert list(scenarios)==cfg['scenarios']
    for nu in cfg['noise_levels']:
        scenarios[f"sweep_{nu:.1e}"]=(base,dict(nu=nu))
    for label,(s,params) in scenarios.items():
        verified={}
        if label in ['clean','sensor','residual','both']:
            for t,name in zip(ts,['free_bit','common_bit']):
                peak=t.bound(s,params.get('nu',F(0)),params.get('rho',F(0)))[0]
                assert peak<t.S
                verified[name]=float(peak)
        err=Perturb(**{k:float(x) if isinstance(x,F) else x for k,x in params.items()})
        yield label,float(s),err,verified


def run(a):
    conf=json.loads(a.config.read_text())
    lib=Library(a.data)
    output=[]
    errors=[]
    count=0
    start=time.monotonic()
    with records(a.data/'stress_inputs.csv.gz') as save_inputs,records(a.data/'stress_runs.csv.gz') as save:
        for i,(L,d,kind) in enumerate(conf['cases']):
            tree=Tree.make(d,kind)
            plans=list(settings(lib,L,d,conf))
            for m,mode in enumerate(conf['modes']):
                data=[]
                for k in range(conf['repeats']):
                    seed=conf['seed0']+(i*len(conf['modes'])+m)*conf['repeats']+k
                    key=dict(case=i,L=L,d=d,topology=kind,mode=mode,seed=seed)
                    par=inputs(1./L,len(tree.depth),mode,seed)
                    for j,point in enumerate(par):
                        save_inputs(input_row(key,tree,j,point))
                    data.append((key,par))
                for label,s,e,verified in plans:
                    for method in conf['methods']:
                        pol=lib.policy(L,d,method,step=s)
                        stats=[]
                        limit=verified.get(method,verified.get('free_bit') if method in ['free_energy','free_center'] else None)
                        for key,par in data:
                            meta=dict(**key,scenario=label,method=method,nu=e.nu,rho=e.rho)
                            summary,_=simulate(pol,tree,par,e)
                            save(dict(**meta,**summary))
                            stats.append(summary)
                            count+=1
                            if limit is not None and summary['peak']>limit+1.e-9:
                                errors.append((meta,limit,summary['peak']))
                        df=pd.DataFrame(stats)
                        row=dict(case=i,L=L,d=d,topology=kind,mode=mode,scenario=label,method=method,
                                 step=pol.step,nu=e.nu,rho=e.rho,S=pol.S,certificate=limit,
                                 samples=len(df),above_S=int((df.peak>pol.S+1e-9).sum()),
                                 late=int(df.late.sum()),bit_error=int(df.bit_error.sum()),
                                 unexcited=int(df.unexcited.sum()),clipped=int(df.clipped.sum()))
                        for k in ['peak','energy','identification_k','identification_xi','terminal','hold_error']:
                            row[k+'_max']=df[k].max()
                            row[k+'_mean']=df[k].mean()
                        output.append(row)
                print(i,L,d,kind,mode,count,'runs',f"{time.monotonic()-start:.1f}s",flush=True)
    a.out.mkdir(parents=True,exist_ok=True)
    df=pd.DataFrame(output)
    df.to_csv(a.out/'stress.csv',index=False)
    (a.data/'stress_exceptions.json').write_text(json.dumps(errors,indent=2)+'\n')
    sub=df[(df.method=='free_bit')&(~df.scenario.str.startswith('sweep'))]
    print(sub.groupby('scenario').agg({'above_S':'sum','late':'sum','bit_error':'sum',
          'identification_k_max':'max','terminal_max':'max'}).to_string())
    print('certified runs checked',int(df.loc[df.certificate.notna(),'samples'].sum()),'excesses',len(errors))
    assert not errors,errors[:3]


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--config',type=Path,default=Path('configs/stress.json'))
    p.add_argument('--data',type=Path,default=Path('data'))
    p.add_argument('--out',type=Path,default=Path('results'))
    run(p.parse_args())

