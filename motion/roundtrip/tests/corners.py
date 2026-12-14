"""Independent linear programs for the physical endpoint constraints.
Do not import the formula until evaluating a solved game. No fitted coefficients.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import linprog
import pandas as pd
from itertools import product
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))

def solve(ka,kb,p,q,route,delay=0.,hold=1.,late=0.,budget=False,record=False):
    """Time relative to A's first rewrite. Unknowns = cost, first A, two B,
    four A next inputs. B decision knows A's response. A next knows B's
    response only in wait branches. Scaling by the signed slope gap.
    """
    tj=p+delay
    assert 0<=tj<=1
    entries=[];bounds=[]
    for i,j in product(range(2),repeat=2):
        ta=(max(1.,tj+q) if route[i] else 1.)+late
        # No further A change by the time B can rewrite again.
        for x in {0.,tj,1.,min(ta,1.+tj),1.+tj}:
            basis=np.zeros(8)
            basis[1]=-ka[i]*min(x,ta)
            basis[2+i]=-kb[j]*max(0.,x-tj)
            basis[4+2*i+(j if route[i] else 0)]=-ka[i]*max(0.,x-ta)
            for sign in (-1,1):
                row=sign*basis
                row[0]=0 if budget else -1
                entries.append(row)
                bounds.append(float(budget)-sign*(hold+x))
    if budget:
        for idx in range(1,8):
            for sign in (-1,1):
                row=np.zeros(8);row[0]=-1;row[idx]=sign
                entries.append(row);bounds.append(0.)
    res=linprog([1.]+7*[0.],A_ub=entries,b_ub=bounds,bounds=[(None,None)]*8,method='highs',
                options=dict(primal_feasibility_tolerance=1.e-9,dual_feasibility_tolerance=1.e-9))
    if res.status==2 and budget:return np.inf
    assert res.success,res.message
    e=max(np.asarray(entries)@res.x-np.asarray(bounds))
    assert e<1.e-7
    return float(res.fun)


def game():
    from envelope import directed,value
    from positive import value as old
    rng=np.random.default_rng(190410)
    pairs=[(*rng.uniform(.5001,.999,2),*rng.uniform(0.,1.,2)) for _ in range(160)]
    pairs.extend(product((.5001,.59,.8,.946),(.52,.79,.8,.987),
                        [0.,.1,.49,.5,.55,.65,.83,.99,1.],[None]))
    pairs.extend(product([.55,.8,.988],[.59,.8],[.01,.22,.67,.99],[0.,.31,.79,1.]))
    rows=[]
    for a,b,p,q in pairs:
        if q is None:q=p
        gen1=(1-a,1+a);gen2=(1-b,1+b)
        v=[solve(gen1,gen2,p,q,route) for route in product([0,1],repeat=2)]
        # The labels in v index actual endpoint routings. The closed form
        # uses active sides of a feasibility interval. Compare fixed routes
        # and the optimum, without identifying an optimizer when tied.
        ref=directed(a,b,p,q,full=True)
        err=max(abs(min(v)-ref[0]),abs(v[0]-ref[-1][0]),abs(v[3]-ref[-1][3]))
        assert err<2.e-7,(a,b,p,q,err,v,ref)
        check=0.
        if p==q and p<=.5:
            check=abs(value(a,b,p,q)-old(a,b,p))
            assert check<1.e-8
        # Later A and B are allowed to make the return update a little later as well.
        alt=[solve(gen1,gen2,p,q,route,delay=.33*(1-p),hold=1.07,late=.03)
             for route in product([0,1],repeat=2)]
        assert min(alt)>min(v)-1.e-7
        rows.append([a,b,p,q,*v,ref[0],err,check,min(alt)])
    df=pd.DataFrame(rows,columns=['a','b','forward','reverse','BB','BW','WB','WW',
               'formula','lp_error','old_error','delayed'])
    df.to_csv('results/game_lp.csv',index=False)
    print('game cases',len(rows),'LPs',8*len(rows),'max discrepancy',df.lp_error.max(),
          'vs short-delay law',df.old_error.max())
    print(df.query("a==.8 and b==.8 and forward==.65 and reverse==.65").to_string(index=False))


def budgets():
    from budget import critical
    from envelope import threshold
    rows=[]
    for p in (0.,.025,.1,.2,.28,.31,.37,.4,.45,.49,.5,.51,.53,.55,.57,.59,.6,.61,.62,.64,.67,.73,.9,.99,1.):
        cut=threshold(p)
        cb=2+np.sqrt(3-2*p)
        for L in np.unique(np.r_[3.01,3.1,3.2,3.3,3.4,3.45,3.5,3.55,3.6,3.65,3.68,3.7,3.73,3.75,4.,5.,5.5,
                                  cb-.001,cb,cb+.001,cut-.001,cut,cut+.001]):
            if L<=3.000001:continue
            K,kind=critical(L,p)
            assert (L<=cut+1e-12)==np.isfinite(K)
            gains=(1/L,1.)
            v=[2*solve(gains,gains,p,p,route,budget=True) for route in product([0,1],repeat=2)]
            assert np.isfinite(K)==np.isfinite(min(v)),(L,p,K,v)
            err=abs(K-min(v)) if np.isfinite(K) else 0.
            assert err<2.e-7,(L,p,K,v,kind)
            rows.append([L,p,K,kind,*v,err])
    d=pd.DataFrame(rows,columns=['L','p','critical','active','BB','BW','WB','WW','error'])
    d.to_csv('results/budget_lp.csv',index=False)
    print('peak cases',len(d),'LPs',4*len(d),'max discrepancy',d.error.max())
    print(d.active.value_counts())
    print(d.query("L==3.45 and p in [0.,.45,.49,.5,.51,.53,.55,.57,.59,.61]").to_string(index=False))

if __name__=='__main__':
    sys.path.append(str(Path(__file__).resolve().parents[2]/'latency'/'tests'))
    game()
    budgets()
