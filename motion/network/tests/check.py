"""Check combinatorial routing independently of DP, cross-integrate stored force traces."""
from pathlib import Path
import sys, json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from channels import route,verify_by_cut,graph,N,Channel,Edge
from plant import Q,V,G
from certified import transform
from scipy.integrate import solve_ivp
import numpy as np
import pandas as pd

def graphs():
    rows=[]
    for kind in ('bus','ring','pair','line','split','hybrid','weighted'):
        for k in (1,2,3):
            edges=graph(kind if kind!='weighted' else 'hybrid',1,k)
            if kind=='weighted':
                edges=tuple(Edge(e.src,e.dst,e.k,1+(j*7%11)/10) for j,e in enumerate(edges))
            for root in range(N):
                cost,path=route(edges,root)
                other=verify_by_cut(edges,root)
                assert np.isclose(cost,other)
                if kind=='ring':assert cost==3*k
                if kind=='bus':assert cost==k
                if kind=='pair':assert cost==4*k
                if kind=='split':assert np.isinf(cost)
                if kind=='line':assert cost==(4*k if not root else np.inf)
                if np.isfinite(cost):
                    for loss in ['periodic','staggered']:
                        link=Channel(edges,root,loss)
                        for b in range(4):
                            payload=np.arange(8).reshape(2,1,4)+b
                            received=link(b,root,payload)
                            assert np.all(received==payload)
                        assert np.isclose(sum(edges[j].fee for _,j,_,_ in link.attempts),4*cost)
                rows.append([kind,k,root+1,cost,other,' '.join(map(str,path))])
    pd.DataFrame(rows,columns=['kind','k','root','dp','cuts','path']).to_csv('results/graphs.csv',index=False)
    print('DP vs subset cut checks',len(rows))

def deriv(t,flat,P,u):
    # Fresh implementation in standard q,v coordinates; solve the full mass matrix.
    z=flat.reshape(-1,4)
    x,y,v,w=z.T
    a,b,d,f,e=P.T
    c=d*np.cos(y)
    q=d*np.sin(y)
    M=np.array([[a+b+2*c,b+c],[b+c,b]]).transpose(2,0,1)
    g=G*e*np.cos(x+y)
    load=np.stack([G*f*np.cos(x)+g,g],-1)
    Cor=np.array([[-q*w,-q*(v+w)],[q*v,0*v]]).transpose(2,0,1)
    rhs=(u-load)[...,None]-Cor@z[:,2:,None]
    acc=np.linalg.solve(M,rhs)
    return np.c_[z[:,2:],acc[...,0]].ravel()

def replay(group,idx,seed):
    with np.load('results/%s_%02d.npz'%(group,idx)) as z:
        P=z['plants'][seed]
        commands=z['command'][:,seed]
        times=z['times']
        truth=z['deviation'][:,seed]
    t=0.;peak=0.
    state=np.tile(np.r_[Q,V],N)
    for b,U,dv in zip(times,commands,truth):
        sol=solve_ivp(deriv,(t,b),state,args=(P,U),method='DOP853',
                      rtol=1.e-13,atol=1.e-15,max_step=(b-t)/3)
        assert sol.success
        state=sol.y[:,-1].copy()
        diff=state.reshape(N,4)-np.r_[Q+b*V,V]-dv
        peak=max(peak,abs(diff).max())
        t=b
    assert peak<1e-12
    return peak
def main():
    graphs()
    raw=pd.read_csv('results/batch.csv')
    checks=[]
    for i,j in [(0,49),(1,50),(5,51)]:
        x=raw[raw.id==i].set_index('seed');y=raw[raw.id==j].set_index('seed')
        cols=['v','p','vabs','pabs','scaled']
        change=abs(x.loc[y.index,cols]-y[cols]).max()
        assert (x.loc[y.index,'joint']==y.joint).all()
        print('steps 8 vs 32',i,j,change.to_dict())
    for group,items in [('raw',[0,1,5,7,13,15,29,54]),('proof',[0,1,4,6,11,16,31]),('rot',[0,4,9,14,19,24])]:
        for i in items:
            for seed in [0,29]:
                pe=replay(group,i,seed)
                checks.append([group,i,seed,pe])
    print('DOP853 traces',len(checks),'maximum state gap',max(c[-1] for c in checks))
    pd.DataFrame(checks,columns=['rawset','id','seed_index','error']).to_csv('results/solver.csv',index=False)
    # Test the five-dimensional inverse on arbitrary parameter vectors.
    rng=np.random.default_rng(431)
    a,b,d,f,e=rng.normal(size=(5,100))
    x,y=Q;u,w=V;h=d*np.cos(y);g=G*e*np.cos(x+y)
    params=transform()@np.stack([a+b+2*h,b+h,b+h,b,
        g+G*f*np.cos(x)-d*np.sin(y)*(2*u*w+w*w),g+d*np.sin(y)*u*u])
    assert np.max(abs(params-np.array([a,b,d,f,e])))<1e-13
    for fpath in sorted(Path('results').glob('*_??.npz')):
        with np.load(fpath) as z:
            assert np.isfinite(z['deviation']).all()
            cmd=z['command']
            assert np.all(np.diff(z['times'])>0)
            if 'attempts' in z and ('gaps' not in z or not z['gaps'].any()):
                assert np.all(z['delivered']==z['frames'][:,:,None,:])
            for j in range(1,len(cmd)):
                stay=~z['writes'][j]
                assert np.array_equal(cmd[j][:,stay],cmd[j-1][:,stay])
    print('verified motion and payload records',len(list(Path('results').glob('*_??.npz'))))
if __name__=='__main__':main()
