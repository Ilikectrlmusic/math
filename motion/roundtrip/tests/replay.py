"""Open-loop re-integration with a fresh mass matrix solver. Paired diagnostics."""
from pathlib import Path
import numpy as np,pandas as pd
from scipy.integrate import solve_ivp
from scipy.stats import t as student
def replay(j,ids):
    with np.load(f'results/trace_{j:02}.npz') as tr:
        P=tr['P'][ids]
        tt=tr['time']
        F=tr['force'][:,ids]
        expected=tr['state'][:,ids]
        assert np.array_equal(expected[...,2:]+tr['noise'][:,ids],tr['obs'][:,ids])
    a,b,c,f,g=P.transpose(2,0,1)
    x=np.zeros_like(expected[0])
    def flow(time,vec):
        q,r,v,w=vec.reshape(x.shape).transpose(2,0,1)
        cross=c*np.cos(q-r)
        S=c*np.sin(q-r)
        M=np.stack([a,cross,cross,b],-1).reshape(a.shape+(2,2))
        rhs=cmd-np.stack([f*np.cos(q)+S*w*w,g*np.cos(r)-S*v*v],-1)
        acc=np.linalg.solve(M,rhs[...,None])[...,0]
        return np.concatenate([np.stack([v,w],-1),acc],-1).ravel()
    last=0.;peak=np.zeros(len(ids));err=peak.copy()
    for time,cmd,end in zip(tt,F,expected):
        sol=solve_ivp(flow,(last,time),x.ravel(),method='DOP853',rtol=1.e-12,atol=1.e-18,
                  t_eval=np.linspace(last,time,33))
        assert sol.success
        X=sol.y.T.reshape((-1,)+x.shape)
        peak=np.maximum(peak,np.ptp(X[...,2:],axis=2).max((0,2))/1.e-5)
        x=X[-1].copy()
        err=np.maximum(err,np.max(abs(x-end),(1,2)))
        last=time
    return err,peak

def main():
    d=pd.read_csv('results/runs.csv')
    rows=[]
    for j in (8,11,13,14,15,31,32,33,34,35,41,47,69,79):
        ids=np.r_[np.arange(10),[31,51,101,181]]
        err,peak=replay(j,ids)
        for i,e,p,v in zip(ids,err,peak,d[d.id==j].peak.to_numpy()[ids]):
            rows.append([j,i,e,p,v,abs(p-v)])
    r=pd.DataFrame(rows,columns=['job','index','state_diff','replay','main','peak_diff'])
    print('DOP853',len(r),'max discrepancies',r.state_diff.max(),r.peak_diff.max())
    assert r.state_diff.max()<1.e-14 and r.peak_diff.max()<1.e-9
    r.to_csv('results/replay.csv',index=False)
    for i,j in [(8,45),(14,55),(34,65)]:
        x=d[d.id==i];y=d[d.id==j]
        print('6 v 24 substeps',i,j,'peak gap',max(abs(x.peak.values-y.peak.values)),
              'risk gap',max(abs(x.risk.values-y.risk.values)))
    # Random part only, same experiment draws and noise, two-arm strategies.
    rows=[]
    for i,j in [(9,11),(9,13),(34,36),(34,31),(34,32),(34,33)]:
        for name in ['peak','effort','risk']:
            def v(k):return d[(d.id==k)&~d.corner][name].to_numpy()
            z=v(i)-v(j)
            sd=np.std(z,ddof=1);m=np.mean(z)
            pad=student.ppf(.975,len(z)-1)*sd/np.sqrt(len(z))
            rows.append([i,j,name,len(z),np.mean(v(i)),np.mean(v(j)),m,sd,m-pad,m+pad])
    df=pd.DataFrame(rows,columns=['i','j','what','n','mean_i','mean_j','difference','sd','lo95','hi95'])
    print(df.to_string(index=False))
    df.to_csv('results/paired.csv',index=False)

if __name__=='__main__':main()
