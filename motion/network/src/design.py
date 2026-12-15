"""New comparison of rotations and root choices on a common finite horizon."""
from itertools import product
from pathlib import Path
from fractions import Fraction
import json
import numpy as np
import pandas as pd
from plant import W,TH,Run
from certified import run,cases
from estimators import fit_record
from report import paired,stats

class Stress(Run):
    def __init__(self,seeds,n,eps,nu,style,sub):
        super().__init__(seeds,n,eps,nu,'clean',sub)
        self.P[:]=TH
        # Approximately extremal corners for 3 different fitted parameters,
        # kept inside the box so reading errors are not always clipped.
        test={'a':((1,1,-1), (1,1,1)),
              'b':((-1,1,-1),(1,1,1)),
              'c':((1,1,-1),(1,1,-1))}
        for ix,signs in zip([1,3],test[style]):
            self.P[:,ix,:3]*=1+.047*np.array(signs)
        pat=np.array(list(product((-1.,1.),repeat=6))).reshape(-1,3,2)
        self.errors[:,[6,9,12],1,2:]=nu*pat

def main():
    par=json.loads(Path('results/rotated.json').read_text())
    t=float(Fraction(par['t']))
    c=(1-t*t)/(1+t*t);s=2*t/(1+t*t)
    opt=W[[1,2,0]]@np.array([[c,s],[-s,c]])
    methods=[('original2',1,W,None),('original4',3,W,None),
             ('reorder2',1,W[[1,2,0]],par['weight']),
             ('rotated2',1,opt,par['weight']),('rotated4',3,opt,par['weight'])]
    data=[];idx=0
    for tag in ('uniform','corners','a','b','c'):
        for name,root,directions,weights in methods:
            sim=Run if tag in ('uniform','corners') else Stress
            n=256 if tag=='uniform' else 64
            df,z=run(cases[3],range(1951000,1951000+n),root,style=tag,vertices=tag=='corners',
                  make_sim=sim,directions=directions,weights=weights)
            assert (df.writes==53).all() and (df.attempts==54).all()
            if name=='rotated4':
                assert df.cum_raw.max()<par['scaled_ceiling']
                assert df.v.max()<par['motion'] and df.vabs.max()<par['vabs']
                assert df.eta.max()<par['eta']
            out=fit_record(z)
            for key in ['adaptive_l1','feasible_gls','nominal_gls','adjusted']:
                z[key]=out[key]
                df[key]=abs(out[key]-z['plants']).max(axis=(1,2))*1e4
            z['directions']=directions
            np.savez_compressed('results/rot_%02d.npz'%idx,**z)
            df['id']=idx;df['design']=name
            data.append(df)
            idx+=1
    df=pd.concat(data,ignore_index=True)
    df.to_csv('results/design.csv',index=False)
    print('same costs, orientation and root ablations')
    print(df[df['style']=='uniform'].groupby('design')[['cumulative','adaptive_l1','feasible_gls','v','effort']].mean())
    print('all sampled maxima')
    print(df.groupby('design')[['cumulative','adaptive_l1','feasible_gls','v','vabs']].max())
    print('fixed implementation and adaptive estimator at 64 endpoint patterns')
    print(df[df['style'].isin(['a','b','c'])].groupby(['style','design'])[['cumulative','adaptive_l1','feasible_gls']].max())
    rows=[]
    for m in ['cumulative','feasible_gls','adaptive_l1','v','effort']:
        X=df[df['style']=='uniform'].pivot(index='seed',columns='design',values=m)
        for key in X:
            if key=='rotated4':continue
            rows.append(dict(metric=m,baseline=key,**paired(X[key],X['rotated4'])))
    pd.DataFrame(rows).to_csv('results/design_paired.csv',index=False)
if __name__=='__main__':main()
