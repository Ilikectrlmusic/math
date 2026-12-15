"""Post-hoc strong comparison, performed after observing held_paired.csv.
All fitting uses commands, timestamps and noisy velocities only.
"""
from pathlib import Path
import sys
from decimal import Decimal,localcontext
import numpy as np
import pandas as pd
from scipy.stats import binomtest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from joints import dyn


def refine(times,force,y,initial,steps):
    # Exact initial state, replay the entire nonlinear motion. Two defect
    # corrections using the frozen regressor as an approximate Jacobian.
    fit=initial.copy()
    Z=np.concatenate([y[-3:],np.broadcast_to(times[-3:,None,None,None],y[-3:,:,:,:1].shape)],-1)
    lhs=Z.transpose(1,2,0,3)
    for iteration in range(2):
        v=[];last=0.
        X=np.zeros((*fit.shape[:2],4))
        for end,u in zip(times,force):
            dt=(end-last)/steps
            for _ in range(steps):
                a=dyn(X,fit,u,1.);b=dyn(X+dt*a/2,fit,u,1.)
                c=dyn(X+dt*b/2,fit,u,1.);d=dyn(X+dt*c,fit,u,1.)
                X+=dt*(a+2*b+2*c+d)/6
            last=end;v.append(X[...,2:].copy())
        A,B,C=fit[...,0],fit[...,1],fit[...,2]
        M=np.stack([A,C,C,B],axis=-1).reshape(*fit.shape[:2],2,2)
        rhs=(np.asarray(v[-3:])-y[-3:]).transpose(1,2,0,3)@M
        D=np.linalg.solve(lhs,rhs)
        fit+=np.stack([D[...,0,0],D[...,1,1],D[...,0,1],D[...,2,0],D[...,2,1]],-1)
    return fit


def main():
    df=pd.read_csv('results/held.csv')
    rows=[];tape={}
    for (ms,block),group in df.groupby(['ms','block']):
        key='held%02d_%02d'%(block,ms)
        with np.load('results/'+key+'.npz') as z:
            times,u=z['times'],z['force']
            obs=z['state'][...,2:]+np.concatenate([z['extra'],z['probe']])
            fit1=refine(times,u,obs,z['plain'],4)
            fit2=refine(times,u,obs,z['plain'],12)
            tape[key]=np.stack([fit1,fit2])
            T=ms*.001
            score=lambda e:np.max(abs(e-z['plant']),(1,2))*T/1.e-11
            assert np.max(abs(score(z['corrected'])-group['corr']))<1e-7
            q=group.copy()
            q['shoot4']=score(fit1);q['shoot12']=score(fit2)
            q['delta']=q.shoot12-q['corr']
            q['grid']=np.max(abs(fit1-fit2),(1,2))*T/1e-11
            rows.append(q)
    np.savez_compressed('results/nonlinear.npz',**tape)
    d=pd.concat(rows,ignore_index=True)
    d.to_csv('results/nonlinear.csv',index=False)
    q=d[d['sample']]
    res=[];gen=np.random.default_rng(820065)
    for ms,x in q.groupby('ms'):
        means=[]
        for block,z in x.groupby('block'):
            v=z.delta.values
            means.append(v[gen.integers(0,len(v),(5000,len(v)))].mean(1))
        lo,hi=np.quantile(np.mean(means,axis=0),[.025,.975])
        res.append(dict(ms=ms,n=len(x),mean_shoot=x.shoot12.mean(),max_shoot=x.shoot12.max(),
            mean_corr=x['corr'].mean(),max_corr=x['corr'].max(),mean_delta=x.delta.mean(),
            sd_delta=x.delta.std(ddof=1),low=lo,high=hi,peak_discrepancy=abs(x.delta).max(),
            peak_grid=x.grid.max(),smaller_corr=(x.delta>0).sum()))
    out=pd.DataFrame(res);out.to_csv('results/nonlinear_summary.csv',index=False)
    assert np.isfinite(out.values).all()
    print(out.to_string(index=False))
    base=pd.read_csv('results/held_paired.csv')
    with localcontext() as ctx:
        ctx.prec=15
        exact=Decimal(2)**(-2047)
        assert base.query('ms==50 and block==-1').improved.iat[0]==2048
        print('50 ms paired signs, all favorable, two-sided p=2^(-2047) approx', exact)
if __name__=='__main__':main()
