"""Replay in physical time, using a generic inertia solve with DOP853.
All sampling statistics describe test distributions, not worst cases.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.integrate import solve_ivp
from scipy.stats import binomtest
from scipy.optimize import minimize_scalar
from positive import lag_weight, opt


def rhs(t,state,P,U):
    X=state.reshape(-1,4)
    x,y,u,w=X.T
    a,b,c,f,g=P.reshape(-1,5).T
    h=c*np.cos(x-y)
    M=np.array([[a,h],[h,b]]).transpose(2,0,1)
    # -partial kinetic energy and potential terms, fully coupled mass matrix.
    R=np.column_stack([f*np.cos(x)+c*w*w*np.sin(x-y),
                        g*np.cos(y)-c*u*u*np.sin(x-y)])
    A=np.linalg.solve(M,(U.reshape(-1,2)-R)[...,None])[...,0]
    return np.column_stack([X[:,2:],A]).ravel()


def replay():
    df=pd.read_csv('results/lift.csv')
    rows=[];rng=np.random.default_rng(517600)
    stats=[]
    for j,z in df.groupby('id'):
        with np.load('results/lift_%02d.npz'%j,allow_pickle=False) as data:
            for key in data.files:assert np.isfinite(data[key]).all()
            cases=[0,1,5,int(z.loc[z['corr'].idxmax(),'index']),int(z.loc[z.v.idxmax(),'index']),55,200]
            cases=np.unique(cases)
            P=data['plant'][cases];times=data['times']
            X=np.zeros(8*len(P));t=0.;gap=0.
            for end,u,y in zip(times,data['force'][:,cases],data['state'][:,cases]):
                sol=solve_ivp(rhs,(t,end),X,args=(P,u),method='DOP853',atol=1.e-17,rtol=1.e-12)
                assert sol.success
                X=sol.y[:,-1];t=end
                gap=max(gap,abs(X-y.ravel()).max())
            assert gap<1.e-13
            rows.append([j,len(cases),gap])
        # Exclude deterministic corners. Only independent draws inside one
        # setting are resampled as paired observations, not across groups.
        q=z.query('index>=9')
        d=(q.plain-q['corr']).values
        samples=d[rng.integers(0,len(d),size=(5000,len(d)))].mean(1)
        lo,hi=np.quantile(samples,[.025,.975])
        pos=(d>0).sum();n=(d!=0).sum()
        stats.append([j,len(q),q.plain.mean(),q['corr'].mean(),d.mean(),d.std(ddof=1),lo,hi,
                      pos,n,binomtest(pos,n,p=.5).pvalue if n else 1.])
    out=pd.DataFrame(rows,columns=['id','cases','gap'])
    out.to_csv('results/lift_solver.csv',index=False)
    print('independent DOP853 histories',out.cases.sum(),'max gap',out.gap.max())
    tab=pd.DataFrame(stats,columns=['id','n','mean_plain','mean_corrected','mean_difference','std_difference',
                    'low','high','improved','nonzero','p_sign'])
    tab.to_csv('results/lift_paired.csv',index=False)
    print(tab[tab.id.isin([10,16,17,18,19])].to_string(index=False))
    main=df.query('id<16 and scale<1')
    above=df.query('id<16 and scale>1')
    assert main.ok.all() and not above.groupby('id').ok.all().any()
    assert main['corr'].max()<150
    print('lower',len(main),'passed',main.ok.sum(),'largest error',main['corr'].max())
    print('above',len(above),'failed',(~above.ok).sum())
    print('T=.05 fewer steps paired maxima',df.query('id==18')[['risk','plain','corr']].max().to_dict())


def verify_envelope():
    # Independent 2D discretization of the initial-information game.
    a=np.linspace(.0001,1,501)[:,None]
    b=a.T
    rows=[]
    for L in [3.,3.72,3.75,4.,5.,6.,7.,8.,9.,10.,12.,20.,50.]:
        D=(L-1)/(L+1)
        x=D*a/(1+D-D*a);y=D*b/(1-D+D*b)
        r=np.minimum(x,y);s=np.maximum(x,y)
        for t in [.01,.1,.25,.49]:
            h=opt(L,t)[0]
            w=np.maximum.reduce([np.zeros_like(r),1-1/(2*r*s),lag_weight(r,s,t)])
            hmesh=.5*(1-(w/(a+b)).max())
            assert -1e-10<hmesh-h<4.e-5
            rows.append([L,t,h,hmesh,hmesh-h])
    df=pd.DataFrame(rows,columns=['L','lag','formula','mesh','difference'])
    print('independent 501 x 501 max error',abs(df.difference).max())
    df.to_csv('results/positive_mesh.csv',index=False)


if __name__=='__main__':
    verify_envelope();replay()
