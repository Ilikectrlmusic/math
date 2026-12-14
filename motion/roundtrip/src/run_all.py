"""Predefined train-free comparisons and out-of-design stresses."""
import json
from pathlib import Path
import pandas as pd
from experiments import run, np, config, critical, SEED


def plan():
    jobs=[]
    def put(L,t,method,K,scale,tag,**kwargs):
        opts=dict(L=L,t=t,method=method,K=K,scale=scale,noise=1.e-16,
            gamma=1.e-5,sub=6,seed=SEED,forced=None)
        opts.update(kwargs)
        jobs.append((tag,opts))
    for p in [.64,.65,.66]:
        h,_=config(9,p,'mix')
        for method in ['mix','blind','wait','team']:
            put(9,p,method,200.,.999,'own')
            put(9,p,method,200.,.999,'same',forced=h)
    for p in [.58875,.59,.6]:
        full=critical(3.35,p)[0]
        opt='early' if p==.58875 else 'peak'
        for method,K in [('early',7.),('peak',7.),(opt,full+.02),('relax',7.),('zero',7.)]:
            put(3.35,p,method,K,.99995,'local')
            if method in ['zero','relax']:
                put(3.35,p,method,K,1.00005,'above')
    for L,t,method,K,scale in [(9,.65,'mix',200.,.999),(9,.65,'team',200.,.999),
                               (3.35,.59,'relax',7.,.99995),(3.35,.59,'peak',9.91,.99995)]:
        put(L,t,method,K,scale,'fine',sub=24)
        for nu,g in [(1e-14,1e-5),(1e-12,1e-5),(1e-13,.001),(1e-11,.004)]:
            put(L,t,method,K,scale,'noise',noise=nu,gamma=g)
        for s in (7417410,7417510,7417610,7417710):
            put(L,t,method,K,scale,'repeat',seed=s)
        put(L,t,method,K,1.002,'large')
    # Appended to preserve job ids for direct comparisons with the pilot.
    for p in [.64,.65,.66]:
        put(9,p,'sim',200.,.999,'own')
        put(9,p,'sim',200.,.999,'same',forced=config(9,p,'mix')[0])
    return jobs


def main():
    jobs=plan()
    Path('results/jobs.json').write_text(json.dumps(jobs,indent=1)+'\n')
    tables=[]
    for j,(tag,opts) in enumerate(jobs):
        d,tape=run(**opts)
        for key,val in opts.items():
            if key!='forced':d[key]=val
        d['tag']=tag;d['id']=j
        tables.append(d)
        np.savez_compressed('results/trace_%02d.npz'%j,**tape)
        print(j,tag,opts['method'],opts['t'],opts['K'], 'pass',int(d.ok.sum()),'wait',d.wait.sum(),
            'peak',round(d.peak.max(),8),'input',round(d.torque.max(),5),'risk',round(d.risk.max(),4),flush=True)
    all_d=pd.concat(tables,ignore_index=True)
    all_d.to_csv('results/runs.csv',index=False)
    summary=all_d.groupby(['id','tag','L','t','method','scale','K','seed','noise','gamma','sub']).agg(
         count=('ok','size'),passed=('ok','sum'),max_ratio=('peak','max'),peak_force=('torque','max'),
         energy=('effort','mean'),n_wait=('wait','sum'),error_mean=('risk','mean'),
         error_max=('risk','max')).reset_index()
    summary.to_csv('results/summary.csv',index=False)

if __name__=='__main__':main()
