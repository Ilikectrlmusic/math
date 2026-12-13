"""First-write obstruction, whole-window dwell witness and stress tests."""
from millisecond import F,N,a,k,I,eps,cert,lo,up
from pathlib import Path
from itertools import product
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from longer import generate,compute,r,np,pd
def limiter():
    radius=(a+k)*F('.1')/(a*F('.01')-k*k)
    rho=F('.01');H=F('4.72656e-7');Hmax=F('4.726562e-7')
    # Even with arbitrary initial input and later policies; assume no update until Hmax.
    D=I*rho**4*((2*k*100+F('.2'))*Hmax**2+2*k*Hmax)
    assert 2*Hmax*(radius-D)>eps
    lower=cert(rho,small=H,adaptive=True)
    assert lower['upper']<lower['sign_lower'] and Hmax/H-1<F('5e-7')
    grid=[]
    for ns in range(5,181,5):
        for pow10 in [-12,-11,-10,-9]:
            try:
                x=cert(F(ns,1000),noise=F(1,10**(-pow10)),small=H,adaptive=True)
                grid.append([ns,pow10,1,x['gap'],x['pair'],x['upper']])
            except AssertionError:
                # Failure of a sufficient test only. The Hmax converse is separate.
                grid.append([ns,pow10,0,None,None,None])
    pd.DataFrame(grid,columns=['ms','log_n','certified','gap','pair','upper']).to_csv('results/horizon.csv',index=False)
    ans=dict(lower_ns=float(H*rho*10**9),infeasible_ns=float(Hmax*rho*10**9),
             gap_ppm=up(10**6*(Hmax/H-1)),max_initial_bias=float(radius))
    print(ans)
    Path('results/dwell_bound.json').write_text(json.dumps(ans,indent=2)+'\n')
def main():
    limiter()
    meta=json.loads(Path('results/hold.json').read_text())
    jobs=[('uniform',256),('corners',128),('alt',64),('positive',64),('negative',64),('clean',16)]
    q=[];H=r('4.72656e-7')
    for j,(name,ns) in enumerate(jobs+[('opposed',16)]*3+[('uniform',32)]):
        seeds=np.arange(4026000,4026000+ns)
        P,Y=generate(seeds,name)
        if name=='opposed':
            P[:,1]=np.array(['.1','.01','.00405','.1','-.1'],dtype=r)
            P[:,2]=np.array(['.1','.01','.00405','-.1','.1'],dtype=r)
            Y=np.sign(Y)
        hh=[H,r('4.726562e-7'),r('5e-7')][j-6] if name=='opposed' else H
        d,z=compute(P,Y,h=hh,adaptive=True,sub=32 if j==9 else 16)
        d['case']=name;d['id']=j;d['index']=np.arange(ns) if name in ('positive','negative') else seeds
        d['ns']=float(hh*10**7)
        d['first']=z['peak'][0,:,0].astype(float)
        d['torque_after']=np.max(abs(z['command'][1:]),(0,2,3)).astype(float)
        if hh==H:
            assert d.ok.all() and d.scaled.max()<meta['upper'] and d.v.max()<meta['pair']
            assert np.min(np.diff(z['times'],axis=0))>=H-r('1e-22')
        else:assert not d.ok.any() and d['first'].min()>1
        print(j,name,ns,'passed',d.ok.sum(),'max pair',d.v.max(),'risk',d.scaled.max(),flush=True)
        np.savez_compressed('results/dwell_%02d.npz'%j,**{k:x.astype('U34') for k,x in z.items()})
        q.append(d)
    d=pd.concat(q,ignore_index=True);d.to_csv('results/dwell.csv',index=False)
    print("RK4 16 vs 32 max error metric change",abs(q[0].scaled[:32]-q[9].scaled).max())
    assert abs(q[0].scaled[:32]-q[9].scaled).max()<1.e-5
if __name__=='__main__':main()
