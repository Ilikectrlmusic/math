"""Cross-integrate archived commands, recompute coefficients, inspect payload causality."""
from pathlib import Path
import json,sys,decimal
from itertools import product
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'network'/'tests'))
from check import replay
decimal.getcontext().prec=55
D=decimal.Decimal

def scalar_replay(name,j,ix):
    with np.load('results/%s_%02d.npz'%(name,j)) as f:
        a,b=map(D,f['plant'][ix,0])
        t=f['times'].reshape(5,-1)
        t=[D(x) for x in t[:,0 if name=='scalar' else ix]]
        u=[D(x) for x in f['trace'][:,ix,0,0]]
        noise=[D(x) for x in f['noise'][ix,:,0]]
        stored=[D(x) for x in f['trace'][:,ix,0,2]]
        est=[D(x) for x in f['fit'][ix,0,:]]
    I=[];x=[]
    for k in range(len(t)):
        val=sum(u[s]*(t[s]-(t[s-1] if s else D(0))) for s in range(k+1))
        I.append(val)
        x.append((val-b*t[k])/a)
    assert max(abs(r-v) for r,v in zip(x,stored))<D('2e-18')
    y0=x[-2]+noise[-2];y1=x[-1]+noise[-1]
    m=(I[-2]-I[-1]*t[-2])/(y0-y1*t[-2])
    f=I[-1]-m*y1
    return float(max(abs(est[0]-m),abs(est[1]-f))/D('1e-13'))

def main():
    rows=[]
    for group,ids in [('trial',[0,1,2,3,5,7,9,15,16,17,18]),('delay',[0,2,3,5,8,15]),('full',[0,3,4,5])]:
        for j in ids:
            for seed in (0,27):
                gap=replay(group,j,seed)
                rows.append([group,j,seed,gap])
    print('full coordinate DOP853 vs shifted RK4',len(rows),'max',max(z[-1] for z in rows))
    pd.DataFrame(rows,columns=['group','id','index','gap']).to_csv('results/solver.csv',index=False)
    df=pd.read_csv('results/trials.csv')
    keys=['risk','vabs','v','p','torque','effort']
    x=df[df.id==1].iloc[:32][keys].values
    y=df[df.id==17][keys].values
    changes=abs(x-y).max(axis=0)
    print('RK4 8 vs 32',dict(zip(keys,changes.tolist())))
    # Peak position is measured on nested but different grids. Compare the
    # same time points separately, then test monotonic refinement of the peaks.
    assert np.delete(changes,3).max()<1.e-8
    with np.load('results/trial_01.npz') as g, np.load('results/trial_17.npz') as h:
        diff=g['deviation'][:,:32]-h['deviation']
        print('same endpoint states',abs(diff).max())
        assert abs(diff).max()<1.e-15
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
    from silent import run,cfg
    finer,tape=run(range(cfg['seed_start'],cfg['seed_start']+32),sub=64,revised=True)
    np.savez_compressed('results/grid_64.npz',**tape)
    finer.to_csv('results/grid64.csv',index=False)
    print('position peaks 8/32/64',x[:,3].max(),y[:,3].max(),finer.p.max(),
           'max 32 to 64 increment',max(finer.p-y[:,3]))
    assert min(y[:,3]-x[:,3])>=-1.e-12 and min(finer.p-y[:,3])>=-1.e-12
    assert max(finer.p)<.001091

    for j in range(16):
        lag=pd.read_csv('results/delay.csv').query('id==@j').delay.iat[0]
        with np.load('results/delay_%02d.npz'%j) as z:
            assert np.all(z['delivered']==z['frames'][:,:,None,:])
            last=np.full(5,-1.)
            times=z['times']
            for fr,edge,copy,dst,start,h,tx,rx in z['log']:
                assert start+h/2<=tx+1e-18 and tx<start+h
                if rx>=0:assert tx<=rx<start+h and rx-tx<=lag+1e-18
                q=int(edge)
                if tx!=last[q]:
                    assert tx-last[q]>=lag-1e-18
                    last[q]=tx
            masks=z['writes'];u=z['command']
            for i in range(1,len(masks)):assert (u[i,:,~masks[i]]==u[i-1,:,~masks[i]]).all()
    for j in [0,8]:
        a=np.load('results/delay_%02d.npz'%j)
        b=np.load('results/delay_%02d.npz'%(j+1))
        assert np.array_equal(a['deviation'],b['deviation'])
        assert not np.array_equal(a['log'],b['log'])
        a.close();b.close()
    vals=[]
    for name,items in [('arrival',range(12)),('scalar',[14,15,16,17,20,21,26,27,59,63])]:
        for j in items:
            for i in [0,1,45,123,254]:
                vals.append([name,j,i,scalar_replay(name,j,i)])
    print('decimal replay vs extended precision',len(vals),'max scaled gap',max(z[-1] for z in vals))
    assert max(z[-1] for z in vals)<1.e-4
    pd.DataFrame(vals,columns=['group','id','index','scaled_gap']).to_csv('results/decimal.csv',index=False)
    for stem in ['trial','delay','arrival','scalar','grid','full','ms','dwell']:
        for p in Path('results').glob(stem+'_??.npz'):
            with np.load(p,allow_pickle=False) as z:
                for k in z:
                    ar=z[k]
                    if ar.dtype.kind=='U':ar=ar.astype(np.longdouble)
                    assert np.isfinite(ar).all(),(p,k)
    print('all archived inputs/traces/outputs finite, delay and masks checked')
if __name__=='__main__':main()
