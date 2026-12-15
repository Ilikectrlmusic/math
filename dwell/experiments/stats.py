"""Paired inference, summaries and accounting. Sampling units are entire networks."""
import argparse,json
from pathlib import Path
import pandas as pd
import numpy as np
from scipy.stats import binomtest


def holm(values):
    values=np.asarray(values,dtype=float)
    order=np.argsort(values)
    x=np.empty_like(values)
    x[order]=np.minimum(1,np.maximum.accumulate((len(values)-np.arange(len(values)))*values[order]))
    return x


def paired(a):
    cfg=json.loads(a.config.read_text())
    df=pd.read_csv(a.data/'study_runs.csv.gz',float_precision='round_trip')
    keys=['case','L','d','topology','mode']
    assert not df.duplicated(['seed','method']).any()
    a.out.mkdir(parents=True,exist_ok=True)
    report=[]
    intervals=[]
    comparisons=[
        ('primary','free_bit','silent'),
        ('secondary','free_energy','free_bit'),
        ('secondary','silent_energy','silent'),
        ('secondary','free_energy','silent_energy'),
        ('secondary','free_center','silent_center'),
        ('secondary','free_constrained','silent_constrained'),
        ('ablation','common_bit','free_bit'),
        ('ablation','free_real','free_bit'),
        ('ablation','flat','free_bit'),
        ('ablation','drop','free_bit'),
        ('ablation','local','silent')]
    rng=np.random.default_rng(cfg['bootstrap_seed'])
    metrics=['peak','rms','energy','effort','terminal','identification_k','identification_xi','hold_error']
    for labels,group in df.groupby(keys,sort=False):
        key=dict(zip(keys,labels))
        n=cfg['repeats']
        idx=np.sort(group.seed.unique())
        assert len(idx)==n
        draws=rng.integers(0,n,size=(cfg['bootstrap'],n))
        # Common resampling across all outcomes and methods within a case and sampling law.
        profiles={}
        for method,part in group.groupby('method',sort=False):
            part=part.set_index('seed').loc[idx]
            assert len(part)==n
            profiles[method]=part
            line=dict(**key,method=method,n=n,nodes=int(part.n.iloc[0]),bits=int(part.bits.iloc[0]),
                      reals=int(part.real_messages.iloc[0]),updates=int(part.changed.sum()),
                      bit_error=int(part.bit_error.sum()),late=int(part.late.sum()))
            for metric in metrics:
                x=part[metric].to_numpy()
                line[metric+'_mean']=np.mean(x)
                line[metric+'_sd']=np.std(x,ddof=1)
                line[metric+'_max']=np.max(x)
                line[metric+'_p95']=np.quantile(x,.95)
                if metric in ['peak','rms','energy']:
                    boot=x[draws].mean(axis=1)
                    line[metric+'_lo'],line[metric+'_hi']=np.quantile(boot,[.025,.975])
            report.append(line)
        for family,m1,m0 in comparisons:
            for metric in ['peak','energy']:
                x=profiles[m1][metric].to_numpy()
                y=profiles[m0][metric].to_numpy()
                diff=x-y
                tol=cfg['sign_tol']
                wins=int((diff<-tol).sum())
                losses=int((diff>tol).sum())
                p=binomtest(wins,wins+losses,p=.5,alternative='two-sided').pvalue if wins+losses else 1.
                boot=diff[draws].mean(axis=1)
                lo,hi=np.quantile(boot,[.025,.975])
                row=dict(**key,family=family,trial=m1,base=m0,metric=metric,
                         estimate=diff.mean(),relative_mean=diff.mean()/y.mean(),
                         sd=diff.std(ddof=1),lo=lo,hi=hi,median=np.median(diff),
                         min=diff.min(),max=diff.max(),wins=wins,losses=losses,
                         ties=n-wins-losses,sign_p=p,worst_seed=int(idx[np.argmax(diff)]))
                intervals.append(row)
    table=pd.DataFrame(intervals)
    table['holm']=table.groupby('family')['sign_p'].transform(holm)
    table['reject_05']=table.holm<.05
    tab=pd.DataFrame(report)
    tab.to_csv(a.out/'study.csv',index=False)
    table.to_csv(a.out/'pairs.csv',index=False)
    print(table.groupby('family').reject_05.agg(['sum','count']))
    print(table[table.family=='primary'][['L','mode','metric','estimate','lo','hi','wins','losses','reject_05']].to_string(index=False))
    energy=table[(table.trial=='free_energy') & (table.base=='free_bit')]
    print(energy.groupby('metric').relative_mean.agg(['min','max']))
    print('minimum rejections under paired mean CI: zero excluded in',(((table.lo>0)|(table.hi<0))&(table.family=='primary')).sum())
    # Check per-device comparisons from serialized data, independently of run-time checks.
    device=pd.read_csv(a.data/'study_nodes.csv.gz',float_precision='round_trip',keep_default_na=False)
    dev=[]
    for name,old in [('free_energy','free_bit'),('silent_energy','silent')]:
        x,y=(device[device.method==m].set_index(['seed','node']).sort_index() for m in [name,old])
        assert x.index.equals(y.index)
        assert (x.sent==y.sent).all() and (x.received==y.received).all()
        d=x.energy-y.energy
        assert (d<=1.e-8*np.maximum(1,y.energy)).all()
        print(name,len(x),'devices; positive drift',d.max(),'improved',int((d<-cfg['sign_tol']).sum()))
        for case,part in x.groupby(['case','L','mode']):
            dd=d.loc[part.index]
            dev.append(dict(method=name,case=case[0],L=case[1],mode=case[2],count=len(dd),
                            improved=(dd<-cfg['sign_tol']).sum(),max_diff=dd.max(),mean_diff=dd.mean(),
                            changed_bits=(part.sent!=y.loc[part.index].sent).sum()))
    pd.DataFrame(dev).to_csv(a.out/'device.csv',index=False)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--data',type=Path,default=Path('data'))
    p.add_argument('--out',type=Path,default=Path('results'))
    p.add_argument('--config',type=Path,default=Path('configs/study.json'))
    paired(p.parse_args())

