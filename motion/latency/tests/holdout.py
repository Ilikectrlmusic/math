"""New draws after fixing the nonlinear correction. See notes/holdout.md."""
import numpy as np
import pandas as pd
import sys
from pathlib import Path
from itertools import product
from scipy.stats import binomtest
from positive import opt
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from lift import run


def main():
    frames=[]
    for j,(L,t) in enumerate(product([4,6,10,20],[.1,.49])):
        seed=832000+j
        gen=np.random.default_rng(seed)
        k=gen.uniform(1/L,1,(264,2));b=gen.uniform(-1,1,(264,2))
        noise=gen.uniform(-1e-11,1e-11,(7,264,2))
        ratio=opt(L,t)[0]
        for ms in [1,10,50]:
            d,z=run(k,b,noise,L,ratio*.98e-5,t,ratio,ms/1000,seed+1000,6)
            d['ms']=ms;d['L']=L;d['lag']=t;d['block']=j;d['seed']=seed
            d['sample']=d['index']>=8
            d['gain']=d.plain-d['corr']
            frames.append(d)
            np.savez_compressed('results/held%02d_%02d.npz'%(j,ms),**z)
    df=pd.concat(frames,ignore_index=True)
    df.to_csv('results/held.csv',index=False)
    out=[]
    gen=np.random.default_rng(842128)
    for ms,t in df[df['sample']].groupby('ms'):
        allrep=[]
        for key,z in t.groupby('block'):
            diff=z.gain.to_numpy();assert len(diff)==256
            samples=diff[gen.integers(0,256,(5000,256))].mean(1)
            allrep.append(samples)
            out.append(stat(ms,key,z,samples))
        out.append(stat(ms,-1,t,np.mean(allrep,axis=0)))
    ans=pd.DataFrame(out)
    ans.to_csv('results/held_paired.csv',index=False)
    print(ans.query('block==-1 or ms==50').to_string(index=False))
    assert np.isfinite(ans.values).all()


def stat(ms,key,z,samples):
    lo,hi=np.quantile(samples,[.025,.975])
    pos=int((z.gain>0).sum());n=int((z.gain!=0).sum())
    p=binomtest(pos,n,p=.5).pvalue if n else 1.
    return dict(ms=ms,block=key,n=len(z),passed=z.ok.sum(),plain=z.plain.mean(),corrected=z['corr'].mean(),
                mean=z.gain.mean(),sd=z.gain.std(ddof=1),low=lo,high=hi,improved=pos,nonzero=n,
                p_sign=p,peak_frozen=z.plain.max(),peak_corr=z['corr'].max(),vel=z.v.max())
if __name__=='__main__':main()
